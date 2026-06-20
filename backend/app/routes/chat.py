"""
Chat routes — AI Assistant API for the Flutter frontend.

Endpoints:
  POST /chat/sync     → Full JSON response (used by Flutter)
  POST /session/new   → Generate a fresh session ID
  GET  /session/{id}  → Get session metadata
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

# ──────────────────────────────────────────────────────────────────────────────
# Make the root `app/` directory importable so graph/orchestrator/etc. are found
# ──────────────────────────────────────────────────────────────────────────────
_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)

from app.schemas.chat_models import (
    ChatRequest,
    ChatSyncResponse,
    SessionResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/chat",
    tags=["AI Assistant"],
)


# ──────────────────────────────────────────────────────────────────────────────
# Lazy-import orchestrator so uvicorn can start even if LangGraph deps are
# missing (they log a warning instead of crashing the whole server).
# ──────────────────────────────────────────────────────────────────────────────

def _get_orchestrator():
    try:
        import importlib
        orch = importlib.import_module("orchestrator")
        return orch
    except Exception as exc:
        logger.error(f"[Chat] Orchestrator import failed: {exc}")
        return None


# ──────────────────────────────────────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────────────────────────────────────

@router.post(
    "/sync",
    response_model=ChatSyncResponse,
    summary="Chat — synchronous JSON response",
    description=(
        "Send a message to the AI assistant and receive a complete JSON response. "
        "This is the endpoint used by the Flutter mobile client."
    ),
)
async def chat_sync(req: ChatRequest):
    """
    Synchronous chat endpoint.

    Runs the full LangGraph pipeline (router → planner → executor → responder)
    and returns a single JSON response.
    """
    orch = _get_orchestrator()

    if orch is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "AI assistant pipeline is not available. "
                "Check that GROQ_API_KEY and all dependencies are installed."
            ),
        )

    try:
        loop = asyncio.get_event_loop()

        result = await loop.run_in_executor(
            None,
            orch.run,
            req.user_id,
            req.session_id or orch.new_session_id(),
            req.message,
        )

        return result

    except Exception as exc:
        logger.exception(f"[Chat/Sync] Error: {exc}")
        raise HTTPException(
            status_code=500,
            detail=f"AI assistant error: {str(exc)}",
        )


# ──────────────────────────────────────────────────────────────────────────────
# Session Routes
# ──────────────────────────────────────────────────────────────────────────────

session_router = APIRouter(
    prefix="/session",
    tags=["Session"],
)


@session_router.post(
    "/new",
    summary="Generate a new session ID",
)
async def create_session() -> dict:
    """Generate a fresh session UUID for a new conversation."""
    orch = _get_orchestrator()

    if orch is None:
        import uuid
        return {"session_id": str(uuid.uuid4())}

    return {"session_id": orch.new_session_id()}


@session_router.get(
    "/{session_id}",
    response_model=SessionResponse,
    summary="Get session metadata",
)
async def get_session_info(session_id: str, user_id: str) -> SessionResponse:
    """Look up turn count, last intent, and existence for a session."""
    orch = _get_orchestrator()

    if orch is None:
        return SessionResponse(
            session_id=session_id,
            user_id=user_id,
            turn_count=0,
            last_intent=None,
            exists=False,
        )

    return orch.get_session(user_id, session_id)
