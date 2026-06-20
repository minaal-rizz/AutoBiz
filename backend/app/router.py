"""
Router agent — intent classifier using Groq.

Responsibilities:
  1. Classify raw_input into one of the supported intents.
  2. Extract entity slots relevant to that intent.
  3. Flag if clarification is needed before Planner proceeds.
  4. Write intent / confidence / entities / clarification metadata into AgentState.
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langsmith import traceable

from state import AgentState, INTENTS

logger = logging.getLogger(__name__)


ROUTER_SYSTEM_PROMPT = """
You are the intent-classification router for an internal AI assistant called AutoBiz.
Your job is to analyse the user's message and return a JSON object only.

## Available intents
| intent         | when to use                                                        |
|----------------|--------------------------------------------------------------------|
| email_read     | user wants to fetch, search, list or summarise emails              |
| email_write    | user wants to draft, send, reply to or forward email               |
| image_gen      | user wants an image created or two images combined                 |
| video_gen      | user wants a video created                                         |
| chat           | general question, conversation or unknown request                  |
| rag_upload     | user is uploading / ingesting a document                           |
| rag_query      | user wants to search or ask questions about their documents        |
| rag_delete     | user wants to delete a document from their knowledge base          |
| workspace      | Slack messages, Google Drive files, Excel sheets                   |
| instagram_post | user wants to draft or post an image to Instagram                  |

## Entity extraction
Extract any slots that are present. Use null for missing fields.

email_read:
{
  "mailbox": str|null,
  "search_query": str|null,
  "limit": int|null
}

email_write:
{
  "to": str|null,
  "subject": str|null,
  "body_hint": str|null,
  "reply_to_id": str|null,
  "action": "draft" | "send"
}

image_gen:
{
  "prompt": str|null,
  "platform": str|null,
  "style": str|null,
  "size": str|null,
  "combine": bool,
  "image_1_file_id": str|null,
  "image_2_file_id": str|null,
  "output_name": str|null,
  "drive_folder_id": str|null,
  "provider": str|null
}

video_gen:
{
  "prompt": str|null,
  "duration_sec": int|null,
  "platform": str|null
}

instagram_post:
{
  "image_url": str|null,
  "caption": str|null,
  "action": "draft" | "post"
}

chat:
{}

rag_upload:
{
  "filename": str|null,
  "doc_id": str|null,
  "mime_type": str|null
}

rag_query:
{
  "query": str|null,
  "top_k": int|null
}

rag_delete:
{
  "doc_id": str|null,
  "filename": str|null
}

workspace:
{
  "tool": str|null,
  "action": str|null,
  "target": str|null,
  "content": str|null
}

## Intent detection hints
- Use rag_query when the user asks things like:
  "what does my document say", "according to my uploaded files",
  "search my docs", "find in my knowledge base", "what does the contract say".
- Use image_gen when the user wants an image generated or two images combined.
- Use video_gen when the user wants a video generated.
- Use instagram_post when the user wants to upload/post an image to Instagram with a caption.
- Use workspace for Slack, Drive, Docs, Calendar, Excel, or Sheets actions.
- Use chat for general conversation or unknown requests.

## Clarification rules
Set clarification_needed = true when:
  - email_write and "to" is null
  - image_gen and "prompt" is null
  - image_gen and combine=true and either image_1_file_id or image_2_file_id is null
  - video_gen and "prompt" is null
  - rag_delete and both doc_id and filename are null
  - workspace and "tool" is null
  - intent confidence < 0.6

Return ONLY valid JSON with this exact shape:
{
  "intent": "<one of the supported intents>",
  "confidence": <float 0.0-1.0>,
  "entities": {},
  "clarification_needed": <true|false>,
  "clarification_message": "<question to ask user, or null>"
}
"""


def _build_llm() -> ChatGroq:
    """
    Build Groq chat model.

    Requires:
      GROQ_API_KEY=...
      GROQ_MODEL=llama-3.3-70b-versatile
    """
    return ChatGroq(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        temperature=0,
        model_kwargs={"response_format": {"type": "json_object"}},
    )


@traceable(name="router_node")
def router_node(state: AgentState) -> dict[str, Any]:
    """
    LangGraph router node.

    Reads:
      raw_input, user_id

    Writes:
      intent, confidence, entities, clarification_needed,
      clarification_message, messages
    """
    raw_input: str = state.get("raw_input", "")
    user_id: str = state.get("user_id", "unknown")

    logger.info(f"[Router] user={user_id} | input='{raw_input[:100]}...'")

    if not raw_input.strip():
        parsed = {
            "intent": "chat",
            "confidence": 1.0,
            "entities": {},
            "clarification_needed": True,
            "clarification_message": "Please enter a message so I can help.",
        }
    else:
        try:
            llm = _build_llm()

            response = llm.invoke(
                [
                    SystemMessage(content=ROUTER_SYSTEM_PROMPT),
                    HumanMessage(content=raw_input),
                ]
            )

            raw_json = response.content or ""
            parsed = _parse_json_safely(raw_json)

        except Exception as exc:
            logger.exception(f"[Router] Groq routing failed: {exc}")
            parsed = _fallback_result(raw_input)

    parsed = _validate_and_sanitise(parsed, raw_input)

    logger.info(
        f"[Router] intent={parsed['intent']} "
        f"confidence={parsed['confidence']:.2f} "
        f"clarification={parsed['clarification_needed']}"
    )

    clarification_message = parsed.get("clarification_message")

    return {
        "intent": parsed["intent"],
        "confidence": parsed["confidence"],
        "entities": parsed.get("entities", {}),
        "clarification_needed": parsed["clarification_needed"],
        "clarification_message": clarification_message,
        "messages": (
            [{"role": "assistant", "content": clarification_message}]
            if parsed["clarification_needed"] and clarification_message
            else []
        ),
    }


def _parse_json_safely(raw_text: str) -> dict[str, Any]:
    """
    Parse Groq response as JSON.

    Handles:
      - clean JSON
      - JSON inside markdown fences
      - accidental text around JSON
    """
    raw_text = (raw_text or "").strip()

    if not raw_text:
        raise ValueError("Empty router response from Groq")

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        pass

    # Remove markdown fences if model returns them accidentally.
    fenced = re.search(r"```(?:json)?\s*(.*?)```", raw_text, flags=re.DOTALL)
    if fenced:
        try:
            return json.loads(fenced.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Extract first JSON object.
    start = raw_text.find("{")
    end = raw_text.rfind("}")

    if start != -1 and end != -1 and end > start:
        return json.loads(raw_text[start : end + 1])

    raise ValueError(f"Could not parse router JSON: {raw_text[:300]}")


def _validate_and_sanitise(parsed: dict[str, Any], raw_input: str) -> dict[str, Any]:
    """
    Ensure router output is safe and complete.
    """
    if not isinstance(parsed, dict):
        parsed = _fallback_result(raw_input)

    intent = parsed.get("intent")

    if intent not in INTENTS:
        logger.warning(f"[Router] Unknown intent '{intent}' — falling back to chat")
        parsed["intent"] = "chat"

    confidence = parsed.get("confidence", 0.5)

    if not isinstance(confidence, (int, float)) or not (0.0 <= float(confidence) <= 1.0):
        confidence = 0.5

    parsed["confidence"] = float(confidence)

    if not isinstance(parsed.get("entities"), dict):
        parsed["entities"] = {}

    parsed["clarification_needed"] = bool(parsed.get("clarification_needed", False))

    clarification_message = parsed.get("clarification_message")
    if clarification_message is not None and not isinstance(clarification_message, str):
        clarification_message = str(clarification_message)

    parsed["clarification_message"] = clarification_message

    # Safety net: if confidence is low, ask a clarification question.
    if parsed["confidence"] < 0.6:
        parsed["clarification_needed"] = True
        parsed["clarification_message"] = (
            clarification_message
            or "Could you clarify what you want me to do?"
        )

    # Intent-specific cleanup and defaults.
    intent = parsed["intent"]
    entities = parsed["entities"]

    if intent == "email_read":
        entities.setdefault("mailbox", "INBOX")
        entities.setdefault("search_query", None)
        entities["limit"] = _safe_int(entities.get("limit"), default=10, minimum=1, maximum=50)

    elif intent == "email_write":
        entities.setdefault("to", None)
        entities.setdefault("subject", None)
        entities.setdefault("body_hint", raw_input)
        entities.setdefault("reply_to_id", None)
        entities.setdefault("action", "draft")

        if not entities.get("to") and entities.get("action") != "send":
            parsed["clarification_needed"] = True
            parsed["clarification_message"] = (
                parsed["clarification_message"]
                or "Who should I send or draft the email to?"
            )

    elif intent == "image_gen":
        entities.setdefault("prompt", raw_input)
        entities.setdefault("platform", "instagram")
        entities.setdefault("style", "professional, high-quality, modern")
        entities.setdefault("size", "1024x1024")
        entities.setdefault("combine", False)
        entities.setdefault("image_1_file_id", None)
        entities.setdefault("image_2_file_id", None)
        entities.setdefault("output_name", None)
        entities.setdefault("drive_folder_id", "")
        entities.setdefault("provider", "gemini")

        if entities.get("combine") and (
            not entities.get("image_1_file_id") or not entities.get("image_2_file_id")
        ):
            parsed["clarification_needed"] = True
            parsed["clarification_message"] = (
                parsed["clarification_message"]
                or "Please provide both image file IDs so I can combine them."
            )

    elif intent == "instagram_post":
        entities.setdefault("image_url", None)
        entities.setdefault("caption", raw_input)
        entities.setdefault("action", "draft")

    elif intent == "video_gen":
        entities.setdefault("prompt", raw_input)
        entities["duration_sec"] = _safe_int(
            entities.get("duration_sec"),
            default=10,
            minimum=3,
            maximum=60,
        )
        entities.setdefault("platform", "instagram")

    elif intent == "rag_query":
        entities.setdefault("query", raw_input)
        entities["top_k"] = _safe_int(
            entities.get("top_k"),
            default=5,
            minimum=1,
            maximum=20,
        )

    elif intent == "rag_upload":
        entities.setdefault("filename", None)
        entities.setdefault("doc_id", None)
        entities.setdefault("mime_type", None)

    elif intent == "rag_delete":
        entities.setdefault("doc_id", None)
        entities.setdefault("filename", None)

        if not entities.get("doc_id") and not entities.get("filename"):
            parsed["clarification_needed"] = True
            parsed["clarification_message"] = (
                parsed["clarification_message"]
                or "Which document should I delete? Please provide the doc_id or filename."
            )

    elif intent == "workspace":
        entities.setdefault("tool", None)
        entities.setdefault("action", "read")
        entities.setdefault("target", None)
        entities.setdefault("content", None)

        if not entities.get("tool"):
            parsed["clarification_needed"] = True
            parsed["clarification_message"] = (
                parsed["clarification_message"]
                or "Which workspace tool should I use — Slack, Drive, Docs, Calendar, or Excel?"
            )

    elif intent == "chat":
        parsed["entities"] = {}

    return parsed


def _safe_int(
    value: Any,
    default: int,
    minimum: int,
    maximum: int,
) -> int:
    try:
        value = int(value)
    except Exception:
        value = default

    return max(minimum, min(maximum, value))


def _fallback_result(raw_input: str) -> dict[str, Any]:
    """
    Safe fallback when Groq routing fails.

    Important:
    This must not reference parsed because parsed may not exist.
    """
    return {
        "intent": "chat",
        "confidence": 0.4,
        "entities": {},
        "clarification_needed": False,
        "clarification_message": None,
    }


def route_after_router(state: AgentState) -> str:
    """
    Conditional edge after router.

    Returns:
      clarify → clarification needed
      planner → continue normal pipeline
    """
    if state.get("clarification_needed"):
        return "clarify"

    return "planner"