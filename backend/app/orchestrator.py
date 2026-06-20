"""
Orchestrator.

The single entry point between FastAPI and LangGraph.
FastAPI never imports or calls LangGraph directly — only this module.

Responsibilities:
  - Build and cache the compiled graph once.
  - Manage lightweight session metadata in memory.
  - Expose:
      run()     -> sync JSON response
      stream()  -> async SSE chunks
      get_session()
      new_session_id()

Session isolation:
  Each (user_id, session_id) pair gets its own LangGraph thread.
  thread_id = f"{user_id}::{session_id}"
"""

from __future__ import annotations

import asyncio
import logging
import os
import uuid
from typing import AsyncGenerator, Any

from langsmith import traceable

from graph import build_graph, initial_state
from responder import stream_response
from schemas import ChatStreamChunk, ChatSyncResponse, SessionResponse
from state import AgentState

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Graph singleton
# ──────────────────────────────────────────────────────────────────────────────

_graph = build_graph()


# ──────────────────────────────────────────────────────────────────────────────
# In-memory session metadata
# ──────────────────────────────────────────────────────────────────────────────

_sessions: dict[str, dict] = {}


def _thread_id(user_id: str, session_id: str) -> str:
    user_id = (user_id or "anonymous").strip()
    session_id = (session_id or new_session_id()).strip()
    return f"{user_id}::{session_id}"


def _get_or_create_session(user_id: str, session_id: str) -> dict:
    tid = _thread_id(user_id, session_id)

    if tid not in _sessions:
        _sessions[tid] = {
            "user_id": user_id,
            "session_id": session_id,
            "turn_count": 0,
            "last_intent": None,

            # Email follow-up memory
            "last_email": None,
            "pending_action": None,
            "draft_context": None,
        }

    return _sessions[tid]


_GRAPH_TIMEOUT = float(os.getenv("GRAPH_TIMEOUT_SEC", "120"))


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _build_config(user_id: str, session_id: str) -> dict:
    return {
        "configurable": {
            "thread_id": _thread_id(user_id, session_id),
        }
    }


def _build_state(
    message: str,
    user_id: str,
    session_id: str,
    uploaded_file: dict | None = None,
) -> AgentState:
    """
    Build initial graph state.

    This assumes graph.initial_state has been updated to accept:
      initial_state(user_message, user_id, session_id, uploaded_file)
    """
    try:
        return initial_state(
            message,
            user_id=user_id,
            session_id=session_id,
            uploaded_file=uploaded_file or {},
        )
    except TypeError:
        # Backward compatibility if graph.initial_state has not been updated yet.
        state = initial_state(message, user_id=user_id)
        state["session_id"] = session_id
        state["uploaded_file"] = uploaded_file or {}
        return state


def _normalise_message(message: str) -> str:
    message = (message or "").strip()

    if not message:
        raise ValueError("message cannot be empty")

    return message


def _to_sync_response(
    result: AgentState,
    session_id: str,
) -> ChatSyncResponse:
    return ChatSyncResponse(
        session_id=session_id,
        intent=result.get("intent", "chat") or "chat",
        confidence=float(result.get("confidence", 0.0) or 0.0),
        entities=result.get("entities", {}) or {},
        tool_plan=result.get("tool_plan", []) or [],
        tool_results=result.get("tool_results", []) or [],
        final_response=result.get("final_response", "") or "",
    )


# ──────────────────────────────────────────────────────────────────────────────
# Email follow-up memory helpers
# ──────────────────────────────────────────────────────────────────────────────

def _extract_emails_from_tool_data(data: Any) -> list[dict]:
    """
    Supports common n8n response shapes:

    1. [email, email]
    2. {"emails": [email, email]}
    3. {"data": [email, email]}
    4. {"body": [email, email]}
    """
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]

    if isinstance(data, dict):
        if isinstance(data.get("emails"), list):
            return [item for item in data["emails"] if isinstance(item, dict)]

        if isinstance(data.get("data"), list):
            return [item for item in data["data"] if isinstance(item, dict)]

        if isinstance(data.get("body"), list):
            return [item for item in data["body"] if isinstance(item, dict)]

    return []


def _remember_context(session: dict, result: AgentState) -> None:
    """
    Save the latest successful email_read or image_gen result into session memory.
    """
    tool_results = result.get("tool_results", []) or []

    for tool_result in tool_results:
        status = tool_result.get("status")
        if status != "success":
            continue

        workflow = tool_result.get("workflow")
        data = tool_result.get("data", {})

        if workflow == "email_read":
            emails = _extract_emails_from_tool_data(data)
            if emails:
                session["last_email"] = emails[0]
                logger.info("[Orchestrator] Remembered last email")

        elif workflow == "image_gen":
            # Save the image url for instagram_post followup
            preview_url = data.get("preview_url") or data.get("drive_url")
            if preview_url:
                session["last_image"] = preview_url
                logger.info("[Orchestrator] Remembered last image")


def _looks_like_draft_request(message: str) -> bool:
    lower = message.lower()

    draft_words = [
        "draft",
        "reply",
        "respond",
        "email back",
        "write an email",
        "create an email",
    ]

    reference_words = [
        "this email",
        "that email",
        "the email",
        "last email",
        "this",
        "that",
    ]

    return any(word in lower for word in draft_words) and (
        "email" in lower or any(word in lower for word in reference_words)
    )


def _prepare_followup_message(session: dict, message: str) -> str:
    """
    If the user is continuing a previous task (email or image gen), convert their short follow-up
    into a complete instruction before sending it to LangGraph.
    """
    lower = message.lower()
    last_email = session.get("last_email")
    last_image = session.get("last_image")

    # --- INSTAGRAM FOLLOWUP ---
    if last_image:
        if "instagram" in lower or "post" in lower or "caption" in lower or "upload" in lower:
            session["pending_action"] = "instagram_post"
            session["draft_context"] = {"image_url": last_image, "caption": ""}
            
            return (
                "The user wants to draft an Instagram post for the last generated image. "
                f"Image URL: {last_image}. "
                "Ask the user what the caption should be or generate one for them. "
                "Do not post it yet."
            )

    if session.get("pending_action") == "instagram_post":
        draft_context = session.get("draft_context", {}) or {}
        
        if "post it" in lower or "yes" in lower and "change" not in lower:
            session["pending_action"] = None
            return (
                "Post the Instagram draft now. "
                f"Image URL: {draft_context.get('image_url')}. "
                f"User instruction: {message}"
            )
        
        return (
            "Create an Instagram caption draft. Do not post it. "
            f"Image URL: {draft_context.get('image_url')}. "
            f"User instruction for the caption: {message}"
        )

    # --- EMAIL FOLLOWUP ---
    if last_email and _looks_like_draft_request(message):
        recipient = (
            last_email.get("sender_email")
            or last_email.get("from")
            or ""
        )

        subject = last_email.get("subject", "")
        reply_subject = subject if subject.lower().startswith("re:") else f"Re: {subject}"

        session["pending_action"] = "email_write"
        session["draft_context"] = {
            "to": recipient,
            "subject": reply_subject,
            "reply_to_id": last_email.get("id", ""),
            "thread_id": last_email.get("thread_id", ""),
            "sender_name": last_email.get("sender_name", ""),
            "original_subject": subject,
            "original_snippet": last_email.get("snippet", ""),
            "original_body": last_email.get("body", ""),
        }

        return (
            "The user wants to create a draft reply for the last-read email. "
            f"The recipient is already known: {recipient}. "
            f"The subject is already known: {reply_subject}. "
            "Ask the user what they want the draft to say. "
            "Do not ask who to send it to. "
            "Do not create the draft yet."
        )

    if session.get("pending_action") == "email_write":
        draft_context = session.get("draft_context", {}) or {}

        if "send it" in lower or ("yes" in lower and "send" in lower):
            session["pending_action"] = None
            return (
                "Send the email draft now. "
                f"To: {draft_context.get('to', '')}. "
                f"Subject: {draft_context.get('subject', '')}. "
                f"Reply to message id: {draft_context.get('reply_to_id', '')}. "
                f"User instruction: {message}"
            )

        return (
            "Create an email draft only. Do not send it. "
            f"To: {draft_context.get('to', '')}. "
            f"Subject: {draft_context.get('subject', '')}. "
            f"Reply to message id: {draft_context.get('reply_to_id', '')}. "
            f"Thread id: {draft_context.get('thread_id', '')}. "
            f"Original email subject: {draft_context.get('original_subject', '')}. "
            f"Original email snippet: {draft_context.get('original_snippet', '')}. "
            f"User instruction for the draft: {message}"
        )

    return message


# ──────────────────────────────────────────────────────────────────────────────
# Synchronous run
# ──────────────────────────────────────────────────────────────────────────────

@traceable(name="orchestrator_run")
def run(
    user_id: str,
    session_id: str,
    message: str,
    uploaded_file: dict | None = None,
) -> ChatSyncResponse:
    """
    Invoke the full LangGraph pipeline synchronously.

    Used by:
      POST /chat/sync
      Gradio non-streaming calls
      tests
    """
    user_id = (user_id or "anonymous").strip()
    session_id = (session_id or new_session_id()).strip()
    message = _normalise_message(message)

    session = _get_or_create_session(user_id, session_id)
    print("\n========== SESSION DEBUG BEFORE ==========")
    print("user_id:", user_id)
    print("session_id:", session_id)
    print("turn_count:", session.get("turn_count"))
    print("last_intent:", session.get("last_intent"))
    print("has_last_email:", session.get("last_email") is not None)
    print("pending_action:", session.get("pending_action"))
    print("draft_context:", session.get("draft_context"))
    print("=========================================\n")
    session["turn_count"] += 1

    # Convert follow-up messages into complete instructions.
    message = _prepare_followup_message(session, message)

    print("\n========== MESSAGE AFTER MEMORY PREP ==========")
    print(message)
    print("==============================================\n")

    config = _build_config(user_id, session_id)
    state = _build_state(
        message=message,
        user_id=user_id,
        session_id=session_id,
        uploaded_file=uploaded_file,
    )

    logger.info(
        f"[Orchestrator] run user={user_id} "
        f"session={session_id} turn={session['turn_count']}"
    )

    try:
        result: AgentState = _graph.invoke(state, config=config)

        # Remember latest context so follow-up messages can refer to it.
        _remember_context(session, result)

        print("\n========== SESSION DEBUG AFTER ==========")
        print("session_id:", session_id)
        print("last_intent:", result.get("intent"))
        print("has_last_email:", session.get("last_email") is not None)
        print("last_email:", session.get("last_email"))
        print("pending_action:", session.get("pending_action"))
        print("draft_context:", session.get("draft_context"))
        print("========================================\n")

    except Exception as exc:
        logger.exception(f"[Orchestrator] Graph execution failed: {exc}")

        result = {
            "session_id": session_id,
            "intent": "chat",
            "confidence": 0.0,
            "entities": {},
            "tool_plan": [],
            "tool_results": [
                {
                    "step": 0,
                    "workflow": "graph",
                    "description": "LangGraph pipeline execution",
                    "status": "error",
                    "error": str(exc),
                    "data": {},
                }
            ],
            "final_response": (
                "Something went wrong while processing your request. "
                "Please check the server logs and try again."
            ),
        }

    session["last_intent"] = result.get("intent", "chat")

    return _to_sync_response(result, session_id)


# ──────────────────────────────────────────────────────────────────────────────
# Streaming run
# ──────────────────────────────────────────────────────────────────────────────

@traceable(name="orchestrator_stream")
async def stream(
    user_id: str,
    session_id: str,
    message: str,
    uploaded_file: dict | None = None,
) -> AsyncGenerator[ChatStreamChunk, None]:
    """
    Async generator that yields ChatStreamChunk events for FastAPI SSE.

    Event order:
      intent
      plan        optional
      result      optional, one per tool result
      token       streamed assistant response
      done
    """
    user_id = (user_id or "anonymous").strip()
    session_id = (session_id or new_session_id()).strip()

    try:
        message = _normalise_message(message)
    except ValueError as exc:
        yield ChatStreamChunk(
            event="error",
            data=str(exc),
            session_id=session_id,
        )
        return

    session = _get_or_create_session(user_id, session_id)
    session["turn_count"] += 1

    # Convert follow-up messages into complete instructions.
    message = _prepare_followup_message(session, message)

    config = _build_config(user_id, session_id)
    state = _build_state(
        message=message,
        user_id=user_id,
        session_id=session_id,
        uploaded_file=uploaded_file,
    )

    logger.info(
        f"[Orchestrator] stream user={user_id} "
        f"session={session_id} turn={session['turn_count']}"
    )

    # Phase 1: Run graph in executor so event loop stays free.
    try:
        loop = asyncio.get_running_loop()

        result: AgentState = await asyncio.wait_for(
            loop.run_in_executor(
                None,
                lambda: _graph.invoke(state, config=config),
            ),
            timeout=_GRAPH_TIMEOUT,
        )

        # Remember latest context so follow-up messages can refer to it.
        _remember_context(session, result)

    except asyncio.TimeoutError:
        logger.error(f"[Orchestrator] Graph timed out after {_GRAPH_TIMEOUT}s")

        yield ChatStreamChunk(
            event="error",
            data=f"Request timed out after {_GRAPH_TIMEOUT}s. Please try again.",
            session_id=session_id,
        )
        return

    except Exception as exc:
        logger.exception(f"[Orchestrator] Graph execution error: {exc}")

        yield ChatStreamChunk(
            event="error",
            data="Something went wrong while processing your request.",
            session_id=session_id,
        )
        return

    session["last_intent"] = result.get("intent", "chat")

    # Phase 2: Emit metadata.
    yield ChatStreamChunk(
        event="intent",
        data={
            "intent": result.get("intent", "chat"),
            "confidence": result.get("confidence", 0.0),
            "entities": result.get("entities", {}) or {},
        },
        session_id=session_id,
    )

    tool_plan = result.get("tool_plan", []) or []
    if tool_plan:
        yield ChatStreamChunk(
            event="plan",
            data=tool_plan,
            session_id=session_id,
        )

    tool_results = result.get("tool_results", []) or []
    for tool_result in tool_results:
        yield ChatStreamChunk(
            event="result",
            data=tool_result,
            session_id=session_id,
        )

    # Phase 3: Stream final response.
    #
    # If graph already produced a final_response, stream that text directly.
    # This avoids making a second Groq call.
    #
    # If final_response is empty, fallback to responder.stream_response().
    final_response = result.get("final_response", "") or ""

    if final_response:
        for token in _chunk_text(final_response):
            yield ChatStreamChunk(
                event="token",
                data=token,
                session_id=session_id,
            )
            await asyncio.sleep(0)

        full_response = final_response

    else:
        full_response = ""

        try:
            for token in stream_response(
                raw_input=result.get("raw_input", message),
                intent=result.get("intent", "chat"),
                tool_results=tool_results,
            ):
                full_response += token

                yield ChatStreamChunk(
                    event="token",
                    data=token,
                    session_id=session_id,
                )

                await asyncio.sleep(0)

        except Exception as exc:
            logger.exception(f"[Orchestrator] Streaming response error: {exc}")

            yield ChatStreamChunk(
                event="error",
                data="Error while generating the final response.",
                session_id=session_id,
            )
            return

    # Phase 4: Done.
    yield ChatStreamChunk(
        event="done",
        data={
            "full_response": full_response,
            "intent": result.get("intent", "chat"),
            "turn": session["turn_count"],
        },
        session_id=session_id,
    )

    logger.info(
        f"[Orchestrator] stream complete user={user_id} "
        f"intent={result.get('intent', 'chat')} chars={len(full_response)}"
    )


def _chunk_text(text: str, chunk_size: int = 24):
    """
    Small text chunker for SSE typing effect when final_response
    has already been generated by the graph.
    """
    if not text:
        return

    for i in range(0, len(text), chunk_size):
        yield text[i : i + chunk_size]


# ──────────────────────────────────────────────────────────────────────────────
# Session lookup
# ──────────────────────────────────────────────────────────────────────────────

def get_session(user_id: str, session_id: str) -> SessionResponse:
    user_id = (user_id or "anonymous").strip()
    session_id = (session_id or "").strip()

    tid = _thread_id(user_id, session_id)
    session = _sessions.get(tid)

    if session is None:
        return SessionResponse(
            session_id=session_id,
            user_id=user_id,
            turn_count=0,
            last_intent=None,
            exists=False,
        )

    return SessionResponse(
        session_id=session_id,
        user_id=session["user_id"],
        turn_count=session["turn_count"],
        last_intent=session["last_intent"],
        exists=True,
    )


# ──────────────────────────────────────────────────────────────────────────────
# New session helper
# ──────────────────────────────────────────────────────────────────────────────

def new_session_id() -> str:
    return str(uuid.uuid4())