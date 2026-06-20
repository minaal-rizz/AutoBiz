"""
Pydantic schemas for the AI chat API.

Used by:
  POST /chat/sync
  GET  /session/new
"""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Payload sent by the Flutter client to start a chat turn."""
    user_id: str = Field(..., description="Supabase user UUID")
    session_id: Optional[str] = Field(default=None, description="Existing session ID, or null to create a new one")
    message: str = Field(..., min_length=1, description="The user's message")
    stream: bool = Field(default=False, description="Whether to use SSE streaming (not supported on mobile yet)")


class ChatSyncResponse(BaseModel):
    """Full JSON response for POST /chat/sync"""
    session_id: str
    intent: str
    confidence: float
    entities: dict[str, Any] = {}
    tool_plan: list[dict[str, Any]] = []
    tool_results: list[dict[str, Any]] = []
    final_response: str


class ChatStreamChunk(BaseModel):
    """Single SSE chunk yielded by the streaming endpoint."""
    event: str
    data: Any
    session_id: str


class SessionResponse(BaseModel):
    """Response for GET /session/{id}"""
    session_id: str
    user_id: str
    turn_count: int
    last_intent: Optional[str] = None
    exists: bool


class HealthResponse(BaseModel):
    """Response for GET /health"""
    status: str
    checks: dict[str, bool] = {}
