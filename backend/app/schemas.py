"""
Top-level schemas module for the AI pipeline.

This file is imported by orchestrator.py, responder.py, and the
FastAPI chat routes using bare `from schemas import ...` statements.
It re-exports everything from app.schemas.chat_models for convenience.
"""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Payload sent by the Flutter client."""
    user_id: str = Field(..., description="Supabase user UUID")
    session_id: Optional[str] = Field(default=None)
    message: str = Field(..., min_length=1)
    stream: bool = Field(default=False)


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
    """Single SSE chunk."""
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
