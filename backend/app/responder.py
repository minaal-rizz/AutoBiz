"""
Responder agent using Groq.

Responsibilities:
  1. Read raw_input + intent + tool_results from AgentState.
  2. Synthesize a clear final response using Groq.
  3. Handle error states gracefully.
  4. Support streaming token chunks for FastAPI SSE.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Generator

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langsmith import traceable

from state import AgentState, Intent

logger = logging.getLogger(__name__)


RESPONDER_PROMPTS: dict[str, str] = {
    "email_read": """
You are a helpful email assistant. The user asked to read or search emails.
Summarise the emails clearly: sender, subject, date, and a 1-2 sentence summary per email.
If no emails were found, say so politely.
""",

    "email_write": """
You are a professional email drafting assistant.
Present the draft clearly. Mention that the user can ask to adjust tone, length, or content before sending.
If the email was sent, confirm it.
""",

    "image_gen": """
You are a creative visual assistant for AutoBiz.

If an image was generated or combined:
1. Confirm what was created.
2. Include preview_url if available.
3. Include drive_url if available.
4. Mention saved file name if available.
5. Suggest 2 quick variations.

Keep the response concise and useful.
""",

    "instagram_post": """
You are a social media assistant.
If the user drafted a caption, show them the caption clearly. Ask them if they want to 'post it' or 'change it'.
If the user posted an image, confirm the post was successful.
""",

    "video_gen": """
You are a creative video production assistant.
Share the video URL or reference, confirm the prompt and duration used,
and suggest next steps.
""",

    "rag_query": """
You are a knowledgeable assistant with access to retrieved document chunks.
Answer using ONLY the retrieved context.
Cite document names/pages when available.
If the context does not contain the answer, say so honestly.
""",

    "workspace": """
You are a productivity assistant integrated with Slack, Google Drive and Excel.
Report what was done clearly. If data was fetched, summarise it.
If something failed, explain why and suggest what to try next.
""",

    "chat": """
You are a helpful, friendly internal AI assistant.
Answer conversationally and accurately.
""",

    "error": """
Something went wrong with the request.
Explain what failed in plain English and tell the user what they can try next.
""",
}

DEFAULT_PROMPT = RESPONDER_PROMPTS["chat"]


def _build_llm(streaming: bool = False, temperature: float | None = None) -> ChatGroq:
    return ChatGroq(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        temperature=(
            float(os.getenv("GROQ_TEMPERATURE", "0.2"))
            if temperature is None
            else temperature
        ),
        streaming=streaming,
    )


def _build_user_message(
    raw_input: str,
    intent: Intent,
    tool_results: list[dict],
) -> str:
    results_text = ""

    for r in tool_results:
        step = r.get("step", "?")
        description = r.get("description", "")
        status = r.get("status", "unknown")

        results_text += f"\n--- Step {step}: {description} ---\n"
        results_text += f"Status: {status.upper()}\n"

        if status == "success":
            results_text += f"Data: {r.get('data', {})}\n"
        else:
            results_text += f"Error: {r.get('error', 'Unknown error')}\n"

    if not tool_results:
        results_text = "(No external tool calls were made.)"

    return (
        f"User's original request:\n{raw_input}\n\n"
        f"Classified intent: {intent}\n\n"
        f"Tool execution results:\n{results_text}\n\n"
        "Now produce the final response for the user."
    )


def stream_response(
    raw_input: str,
    intent: Intent,
    tool_results: list[dict],
) -> Generator[str, None, None]:
    has_errors = any(r.get("status") == "error" for r in tool_results)

    system_prompt = RESPONDER_PROMPTS.get(
        "error" if has_errors else intent,
        DEFAULT_PROMPT,
    )

    llm = _build_llm(streaming=True, temperature=0.2)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=_build_user_message(raw_input, intent, tool_results)),
    ]

    for chunk in llm.stream(messages):
        token = getattr(chunk, "content", None)
        if token:
            yield token


@traceable(name="responder_node")
def responder_node(state: AgentState) -> dict[str, Any]:
    raw_input: str = state.get("raw_input", "")
    intent: Intent = state.get("intent", "chat")
    tool_results: list[dict] = state.get("tool_results", [])

    logger.info(f"[Responder] intent={intent} results={len(tool_results)} step(s)")

    has_errors = any(r.get("status") == "error" for r in tool_results)

    system_prompt = RESPONDER_PROMPTS.get(
        "error" if has_errors else intent,
        DEFAULT_PROMPT,
    )

    llm = _build_llm(streaming=False, temperature=0.2)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=_build_user_message(raw_input, intent, tool_results)),
    ]

    try:
        response = llm.invoke(messages)
        final_response = response.content or ""

    except Exception as exc:
        logger.exception(f"[Responder] Groq response failed: {exc}")
        final_response = (
            "I could not generate a response because the Groq chat request failed. "
            "Please check GROQ_API_KEY, GROQ_MODEL, and your internet/API connection."
        )

    logger.info(f"[Responder] Generated response ({len(final_response)} chars)")

    return {
        "final_response": final_response,
        "messages": [{"role": "assistant", "content": final_response}],
    }