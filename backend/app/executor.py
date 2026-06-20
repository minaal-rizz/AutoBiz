"""
Executor agent.

Responsibilities:
  1. Iterate through tool_plan (produced by Planner).
  2. Call each n8n webhook via HTTP POST.
  3. Support step-result interpolation: later steps can reference {{step_N_result}}.
  4. Retry transient failures with exponential back-off.
  5. Collect all responses into tool_results list.
  6. Never raise — always return a structured error payload so the Responder
     can handle failures gracefully without crashing the graph.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from typing import Any

import httpx
from langsmith import traceable

from state import AgentState

logger = logging.getLogger(__name__)

# ── Config ─────────────────────────────────────────────────────────────────────
N8N_API_KEY       = os.getenv("N8N_API_KEY", "")
REQUEST_TIMEOUT   = float(os.getenv("EXECUTOR_TIMEOUT_SEC", "30"))
MAX_RETRIES       = int(os.getenv("EXECUTOR_MAX_RETRIES", "3"))
RETRY_BASE_DELAY  = float(os.getenv("EXECUTOR_RETRY_BASE_DELAY", "1.5"))


# ── HTTP client (shared, connection-pooled) ────────────────────────────────────

def _get_headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if N8N_API_KEY:
        headers["X-N8N-API-KEY"] = N8N_API_KEY
    return headers


# ── Step-result interpolation ─────────────────────────────────────────────────
# Allows a later step's payload to reference a prior step's output.
# Example payload value: "{{step_1_result.email_id}}"

_PLACEHOLDER_RE = re.compile(r"\{\{step_(\d+)_result(?:\.([^}]+))?\}\}")


def _interpolate(value: Any, results: list[dict]) -> Any:
    """Recursively replace {{step_N_result.key}} placeholders in payload values."""
    if isinstance(value, str):
        def replacer(m: re.Match) -> str:
            step_idx = int(m.group(1)) - 1          # 1-indexed → 0-indexed
            key_path = m.group(2)                    # optional dot-path
            if step_idx < 0 or step_idx >= len(results):
                return ""
            data = results[step_idx].get("data", {})
            if key_path:
                for key in key_path.split("."):
                    data = data.get(key, "") if isinstance(data, dict) else ""
            return str(data) if data else ""
        return _PLACEHOLDER_RE.sub(replacer, value)

    if isinstance(value, dict):
        return {k: _interpolate(v, results) for k, v in value.items()}

    if isinstance(value, list):
        return [_interpolate(item, results) for item in value]

    return value


# ── Single webhook call with retry ────────────────────────────────────────────

async def _call_webhook(
    step: dict,
    results_so_far: list[dict],
    client: httpx.AsyncClient,
) -> dict[str, Any]:
    """
    Call a single n8n webhook and return a structured result dict.
    Retries up to MAX_RETRIES times on network/5xx errors.
    """
    url     = step["url"]
    method  = step.get("method", "POST").upper()
    payload = _interpolate(step.get("payload", {}), results_so_far)
    step_n  = step["step"]

    last_error: str = ""

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(
                f"[Executor] step={step_n} attempt={attempt}/{MAX_RETRIES} "
                f"url={url}"
            )
            t0 = time.monotonic()

            if method == "POST":
                resp = await client.post(url, json=payload, timeout=REQUEST_TIMEOUT)
            elif method == "GET":
                resp = await client.get(url, params=payload, timeout=REQUEST_TIMEOUT)
            else:
                resp = await client.request(method, url, json=payload, timeout=REQUEST_TIMEOUT)

            elapsed = round(time.monotonic() - t0, 3)

            # n8n returns 200 on success; treat 4xx as non-retriable
            if resp.status_code < 400:
                try:
                    data = resp.json()
                except Exception:
                    data = {"raw": resp.text}

                logger.info(f"[Executor] step={step_n} ✓ status={resp.status_code} elapsed={elapsed}s")
                return {
                    "step":        step_n,
                    "workflow":    step["workflow"],
                    "description": step.get("description", ""),
                    "status":      "success",
                    "http_status": resp.status_code,
                    "elapsed_sec": elapsed,
                    "data":        data,
                }

            # 4xx — don't retry
            if 400 <= resp.status_code < 500:
                error_msg = f"HTTP {resp.status_code}: {resp.text[:200]}"
                logger.error(f"[Executor] step={step_n} client error — {error_msg}")
                return _error_result(step, error_msg, retriable=False)

            # 5xx — retry
            last_error = f"HTTP {resp.status_code}: {resp.text[:200]}"
            logger.warning(f"[Executor] step={step_n} server error attempt={attempt} — {last_error}")

        except httpx.TimeoutException:
            last_error = f"Timeout after {REQUEST_TIMEOUT}s"
            logger.warning(f"[Executor] step={step_n} timeout attempt={attempt}")

        except httpx.RequestError as exc:
            last_error = f"Network error: {exc}"
            logger.warning(f"[Executor] step={step_n} network error attempt={attempt}: {exc}")

        # Exponential back-off before next retry
        if attempt < MAX_RETRIES:
            delay = RETRY_BASE_DELAY * (2 ** (attempt - 1))
            logger.info(f"[Executor] step={step_n} retrying in {delay:.1f}s...")
            await asyncio.sleep(delay)

    # All retries exhausted
    logger.error(f"[Executor] step={step_n} all retries failed — {last_error}")
    return _error_result(step, last_error, retriable=True)


def _error_result(step: dict, error: str, retriable: bool) -> dict[str, Any]:
    return {
        "step":        step["step"],
        "workflow":    step["workflow"],
        "description": step.get("description", ""),
        "status":      "error",
        "error":       error,
        "retriable":   retriable,
        "data":        {},
    }


# ── Executor node ──────────────────────────────────────────────────────────────

@traceable(name="executor_node")
def executor_node(state: AgentState) -> dict[str, Any]:
    """
    LangGraph node (sync wrapper around async execution).
    Reads tool_plan, writes tool_results.
    """
    tool_plan: list[dict] = state.get("tool_plan", [])
    user_id:   str        = state.get("user_id", "unknown")

    # No tools to call (e.g. chat intent)
    if not tool_plan:
        logger.info("[Executor] Empty tool plan — skipping")
        return {"tool_results": []}

    logger.info(f"[Executor] Executing {len(tool_plan)} step(s) for user={user_id}")

    # Run async execution in a new event loop (LangGraph nodes are sync by default)
    results = asyncio.run(_execute_plan(tool_plan))

    # Log summary
    success = sum(1 for r in results if r["status"] == "success")
    logger.info(f"[Executor] Completed: {success}/{len(results)} steps succeeded")

    return {"tool_results": results}


async def _execute_plan(tool_plan: list[dict]) -> list[dict[str, Any]]:
    """
    Execute all steps sequentially (order matters — later steps may
    reference earlier results via interpolation).
    """
    results: list[dict] = []

    async with httpx.AsyncClient(headers=_get_headers()) as client:
        for step in sorted(tool_plan, key=lambda s: s["step"]):
            result = await _call_webhook(step, results, client)
            results.append(result)

            # Hard stop on non-retriable errors — no point calling step 2
            # if step 1 failed with a 4xx (e.g. bad credentials)
            if result["status"] == "error" and not result.get("retriable"):
                logger.error(
                    f"[Executor] Non-retriable error at step {step['step']} — "
                    "aborting remaining steps"
                )
                break

    return results