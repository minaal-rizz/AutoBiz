"""
Shared AgentState definition.
All nodes read from and write to this typed dict.
"""

from __future__ import annotations

from typing import Annotated, Any
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages


INTENTS = [
    "email_read",
    "email_write",
    "image_gen",
    "video_gen",
    "chat",
    "rag_upload",
    "rag_query",
    "rag_delete",
    "workspace",
    "instagram_post",
]

Intent = str


class AgentState(TypedDict, total=False):
    # Input
    user_id: str
    session_id: str
    raw_input: str

    # Optional file upload payload for graph-based RAG upload
    uploaded_file: dict[str, Any]

    # Router outputs
    intent: Intent
    confidence: float
    entities: dict[str, Any]
    clarification_needed: bool
    clarification_message: str | None

    # Planner outputs
    tool_plan: list[dict[str, Any]]

    # Executor outputs
    tool_results: list[dict[str, Any]]

    # Responder outputs
    final_response: str

    # Conversation history
    messages: Annotated[list, add_messages]