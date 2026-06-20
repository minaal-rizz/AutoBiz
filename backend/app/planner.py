"""
Planner agent.

Responsibilities:
  1. Read intent + entities from AgentState (set by Router).
  2. Decide WHAT needs to happen — which n8n workflows to call, in what order.
  3. Produce tool_plan: an ordered list of n8n webhook descriptors.
  4. Each plan step includes: workflow name, webhook URL, HTTP method, payload.

Design principles:
  - Rule-based fast path for simple single-step intents (email_read, image_gen, etc.)
  - LLM-assisted planning for complex multi-step intents (e.g. "read my emails,
    summarise them and post the summary to Slack")
  - Every plan step is self-contained — the Executor can call them independently.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from langsmith import traceable

from state import AgentState, Intent

logger = logging.getLogger(__name__)

# ── n8n webhook registry ───────────────────────────────────────────────────────
# Maps logical workflow names → webhook URLs on your self-hosted n8n instance.
# Update these URLs to match your actual n8n webhook paths.

N8N_BASE = os.getenv("N8N_BASE_URL", "http://localhost:5678")

WEBHOOK_REGISTRY: dict[str, str] = {
    "email_read": f"{N8N_BASE}/webhook/email-read",
    "email_write": f"{N8N_BASE}/Write/email-write",

    # Your current local test image generation webhook
    "image_gen": f"{N8N_BASE}/webhook/image-gen",
    "image_combine": f"{N8N_BASE}/webhook/image-gen",

    "video_gen": f"{N8N_BASE}/webhook/video-gen",

    
}

# ── Simple intents: rule-based single-step plans ──────────────────────────────
# For straightforward intents the Router already extracted all we need.
# No LLM call required — just map intent + entities → one webhook call.

def _plan_email_read(entities: dict, user_id: str) -> list[dict]:
    return [{
        "step":        1,
        "workflow":    "email_read",
        "url":         WEBHOOK_REGISTRY["email_read"],
        "method":      "POST",
        "payload": {
            "user_id":      user_id,
            "mailbox":      entities.get("mailbox", "INBOX"),
            "search_query": entities.get("search_query"),
            "limit":        entities.get("limit", 10),
        },
        "description": "Fetch emails from Gmail via n8n",
    }]


def _plan_email_write(entities: dict, user_id: str) -> list[dict]:
    return [{
        "step":        1,
        "workflow":    "email_write",
        "url":         WEBHOOK_REGISTRY["email_write"],
        "method":      "POST",
        "payload": {
            "user_id":      user_id,
            "to":           entities.get("to"),
            "subject":      entities.get("subject"),
            "body_hint":    entities.get("body_hint"),
            "reply_to_id":  entities.get("reply_to_id"),
            "action":       entities.get("action", "draft"),
        },
        "description": "Draft or send email via Gmail n8n workflow",
    }]


def _plan_image_gen(entities: dict, user_id: str) -> list[dict]:
    """
    Handles both operations:
      - create_image  → text to image via GPT-image-1 or Gemini
      - combine_images → fetch 2 Drive files + Gemini edit
    The n8n Switch node reads the 'operation' field to branch correctly.
    """
    combine    = entities.get("combine", False)
    operation  = "combine_images" if combine else "create_image"
    workflow   = "image_combine" if combine else "image_gen"

    base_payload = {
        "operation":       operation,
        "user_id":         user_id,
        "prompt":          entities.get("prompt"),
        "style":           entities.get("style", "professional, high-quality"),
        "output_name":     entities.get("output_name", f"autobiz_{user_id}"),
        "folder_id":       entities.get("drive_folder_id", ""),
    }

    if combine:
        # Branch B — combine two existing Drive images
        base_payload.update({
            "image_1_file_id": entities.get("image_1_file_id"),
            "image_2_file_id": entities.get("image_2_file_id"),
        })
        description = "Combine two Drive images via Gemini image edit"
    else:
        # Branch A — generate new image from text
        base_payload.update({
            "platform": entities.get("platform", "instagram"),
            "size":     entities.get("size", "1024x1024"),
            "provider": entities.get("provider", "gpt-image-1"),  # gpt-image-1 | gemini
        })
        description = "Generate image from text via AI image model → save to Drive"

    return [{
        "step":        1,
        "workflow":    workflow,
        "url":         WEBHOOK_REGISTRY[workflow],
        "method":      "POST",
        "payload":     base_payload,
        "description": description,
    }]


def _plan_instagram_post(entities: dict, user_id: str) -> list[dict]:
    return [{
        "step":        1,
        "workflow":    "instagram_post",
        "url":         WEBHOOK_REGISTRY.get("instagram_post", f"{N8N_BASE}/webhook/instagram-post"),
        "method":      "POST",
        "payload": {
            "user_id":   user_id,
            "image_url": entities.get("image_url"),
            "caption":   entities.get("caption"),
            "action":    entities.get("action", "draft"),
        },
        "description": "Draft or post an image to Instagram",
    }]

def _plan_video_gen(entities: dict, user_id: str) -> list[dict]:
    return [{
        "step":        1,
        "workflow":    "video_gen",
        "url":         WEBHOOK_REGISTRY["video_gen"],
        "method":      "POST",
        "payload": {
            "user_id":      user_id,
            "prompt":       entities.get("prompt"),
            "duration_sec": entities.get("duration_sec", 10),
            "platform":     entities.get("platform", "instagram"),
            "provider":     "runway",   # runway | kling
        },
        "description": "Generate video via Runway API",
    }]


def _plan_rag_upload(entities: dict, user_id: str, uploaded_file: dict = None) -> list[dict]:
    """
    Upload + chunk + embed a document into Pinecone.
    The file (base64) comes from AgentState.uploaded_file, set by FastAPI
    before invoking the graph.
    """
    file = uploaded_file or {}
    return [{
        "step":        1,
        "workflow":    "rag_upload",
        "url":         WEBHOOK_REGISTRY["rag_upload"],
        "method":      "POST",
        "payload": {
            "user_id":        user_id,
            # Pinecone namespace = user_id so docs are isolated per user
            "namespace":      f"user_{user_id}",
            "filename":       file.get("filename") or entities.get("filename"),
            "mime_type":      file.get("mime_type") or entities.get("mime_type"),
            "size_bytes":     file.get("size_bytes", 0),
            # Base64 file content — n8n decodes + parses this
            "content_base64": file.get("content_base64"),
            # Chunking config
            "chunk_size":     500,
            "chunk_overlap":  50,
        },
        "description": "Parse, chunk, embed and upsert document into Pinecone",
    }]


def _plan_rag_query(entities: dict, user_id: str) -> list[dict]:
    """
    Semantic search across ALL documents the user has uploaded.
    Namespace = user_{user_id} so results are always user-scoped.
    """
    return [{
        "step":        1,
        "workflow":    "rag_query",
        "url":         WEBHOOK_REGISTRY["rag_query"],
        "method":      "POST",
        "payload": {
            "user_id":   user_id,
            "namespace": f"user_{user_id}",
            "query":     entities.get("query"),
            "top_k":     entities.get("top_k", 5),
        },
        "description": "Embed query → Pinecone similarity search → return top-k chunks",
    }]


def _plan_rag_delete(entities: dict, user_id: str) -> list[dict]:
    """
    Delete all Pinecone vectors belonging to a specific document.
    Uses metadata filter: doc_id = entities.doc_id within user namespace.
    """
    return [{
        "step":        1,
        "workflow":    "rag_delete",
        "url":         WEBHOOK_REGISTRY["rag_delete"],
        "method":      "POST",
        "payload": {
            "user_id":   user_id,
            "namespace": f"user_{user_id}",
            "doc_id":    entities.get("doc_id"),
            "filename":  entities.get("filename"),
        },
        "description": "Delete all Pinecone vectors for this document",
    }]


def _plan_workspace(entities: dict, user_id: str) -> list[dict]:
    """
    Routes to the correct n8n workspace webhook based on tool + action.

    Slack  → read (fetch messages), write (post message), list (list channels)
    Drive  → read (get file), write (upload/create), list (list folder), delete (trash)
    Excel  → read (get sheet data), write (append/update rows), list (list sheets)
    """
    tool   = (entities.get("tool") or "slack").lower()
    action = (entities.get("action") or "read").lower()

    # Build specific payloads per tool
    if tool == "slack":
        payload = {
            "user_id": user_id,
            "action":  action,
            # target = channel name/ID e.g. "#general" or "C012AB3CD"
            "channel": entities.get("target") or entities.get("channel"),
            # content = message text for write action
            "message": entities.get("content") or entities.get("message"),
            # For read: how many messages to fetch
            "limit":   entities.get("limit", 20),
        }
        description = f"Slack: {action} in channel {payload['channel']}"

    elif tool == "drive":
        payload = {
            "user_id":   user_id,
            "action":    action,
            # target = file ID or folder ID
            "file_id":   entities.get("target") or entities.get("file_id"),
            "folder_id": entities.get("folder_id"),
            "filename":  entities.get("filename"),
            "content":   entities.get("content"),
        }
        description = f"Google Drive: {action} file/folder"

    elif tool == "excel":
        payload = {
            "user_id":    user_id,
            "action":     action,
            # target = spreadsheet ID or name
            "file_id":    entities.get("target") or entities.get("file_id"),
            "sheet_name": entities.get("sheet_name") or entities.get("tab"),
            # For write: rows to append (list of dicts)
            "rows":       entities.get("rows") or entities.get("content"),
            # For read: optional range e.g. "A1:D10"
            "range":      entities.get("range"),
        }
        description = f"Excel: {action} on sheet {payload['sheet_name']}"

    else:
        # Fallback for unrecognised tool
        payload = {
            "user_id": user_id,
            "tool":    tool,
            "action":  action,
            "target":  entities.get("target"),
            "content": entities.get("content"),
        }
        description = f"Workspace: {action} on {tool}"

    workflow_key = f"{tool}_{action}"
    url          = WEBHOOK_REGISTRY.get(workflow_key, f"{N8N_BASE}/webhook/{tool}-{action}")

    return [{
        "step":        1,
        "workflow":    workflow_key,
        "url":         url,
        "method":      "POST",
        "payload":     payload,
        "description": description,
    }]


# ── Simple intent → plan dispatcher ───────────────────────────────────────────

SIMPLE_PLANNERS = {
    "email_read":  _plan_email_read,
    "email_write": _plan_email_write,
    "image_gen":   _plan_image_gen,
    "instagram_post": _plan_instagram_post,
    "video_gen":   _plan_video_gen,
    "rag_upload":  _plan_rag_upload,
    "rag_query":   _plan_rag_query,
    "rag_delete":  _plan_rag_delete,
    "workspace":   _plan_workspace,
}


# ── LLM-assisted planner for complex / multi-step intents ─────────────────────

PLANNER_SYSTEM_PROMPT = """
You are a planning agent for an internal AI assistant.
Given the user's intent, entities, and available n8n workflows, 
produce a JSON array of ordered steps to fulfil the request.

Available workflows and their webhook URLs:
{webhook_registry}

Each step must follow this schema:
{{
  "step":        <int>,
  "workflow":    "<workflow_name>",
  "url":         "<full webhook URL>",
  "method":      "POST",
  "payload":     {{ <key-value pairs to send to n8n> }},
  "description": "<one sentence explaining this step>"
}}

Rules:
- Use the minimum number of steps needed.
- Steps run sequentially — later steps can reference results from earlier ones
  using the placeholder {{step_N_result}} in their payload values.
- Always include user_id in every payload.
- Return ONLY a valid JSON array, no markdown, no explanation.
"""


def _llm_plan(
    raw_input: str,
    intent: Intent,
    entities: dict,
    user_id: str,
) -> list[dict]:
    """Use Groq to plan complex multi-step workflows."""
    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        temperature=0,
        model_kwargs={"response_format": {"type": "json_object"}},
    )

    registry_text = "\n".join(
        f"  {name}: {url}" for name, url in WEBHOOK_REGISTRY.items()
    )

    system = PLANNER_SYSTEM_PROMPT.format(webhook_registry=registry_text)

    user_msg = (
        f"User request: {raw_input}\n"
        f"Classified intent: {intent}\n"
        f"Extracted entities: {entities}\n"
        f"User ID: {user_id}\n\n"
        "Return a JSON object with this exact shape:\n"
        '{"steps": [ ... ]}'
    )

    try:
        response = llm.invoke([
            SystemMessage(content=system),
            HumanMessage(content=user_msg),
        ])

        parsed = json.loads(response.content)

        if isinstance(parsed, dict):
            steps = parsed.get("steps", [])
        elif isinstance(parsed, list):
            steps = parsed
        else:
            steps = []

        if not isinstance(steps, list):
            return []

        return steps

    except Exception as exc:
        logger.exception(f"[Planner] Groq planning failed: {exc}")
        return []

# ── Planner node ───────────────────────────────────────────────────────────────

@traceable(name="planner_node")
def planner_node(state: AgentState) -> dict[str, Any]:
    """
    LangGraph node.
    Reads intent + entities, writes tool_plan.
    """
    intent:    Intent   = state["intent"]
    entities:  dict     = state.get("entities", {})
    user_id:   str      = state.get("user_id", "unknown")
    raw_input: str      = state.get("raw_input", "")

    logger.info(f"[Planner] intent={intent} user={user_id}")

    # ── Chat: no tool calls needed ─────────────────────────────────────────────
    if intent == "chat":
        logger.info("[Planner] Chat intent — no tool plan needed")
        return {"tool_plan": []}

    # ── Simple intents: rule-based fast path ───────────────────────────────────
    if intent in SIMPLE_PLANNERS:
        plan = SIMPLE_PLANNERS[intent](entities, user_id)
        logger.info(f"[Planner] Rule-based plan: {len(plan)} step(s)")
        return {"tool_plan": plan}

    # ── Fallback: LLM-assisted planner ────────────────────────────────────────
    logger.info("[Planner] Using LLM-assisted planner")
    plan = _llm_plan(raw_input, intent, entities, user_id)
    logger.info(f"[Planner] LLM plan: {len(plan)} step(s)")
    return {"tool_plan": plan}