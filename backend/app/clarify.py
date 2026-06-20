"""
Clarify node.

Stable FastAPI/Gradio version.

Instead of using LangGraph interrupt(), this node returns the clarification
question directly as final_response. This prevents API hangs and makes
/chat/sync and /chat streaming behave cleanly.
"""

from __future__ import annotations

from typing import Any

from state import AgentState


def clarify_node(state: AgentState) -> dict[str, Any]:
    clarification_message = state.get("clarification_message")

    if not clarification_message:
        clarification_message = _latest_assistant_message(state)

    if not clarification_message:
        clarification_message = "Could you provide a bit more detail so I can help properly?"

    return {
        "final_response": clarification_message,
        "tool_plan": [],
        "tool_results": [],
        "messages": [
            {
                "role": "assistant",
                "content": clarification_message,
            }
        ],
    }


def _latest_assistant_message(state: AgentState) -> str | None:
    messages = state.get("messages", [])

    for message in reversed(messages):
        if isinstance(message, dict) and message.get("role") == "assistant":
            return message.get("content")

        if hasattr(message, "type") and message.type == "ai":
            return getattr(message, "content", None)

    return None