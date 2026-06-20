"""
metadata_store.py

Supabase-backed document and chat metadata registry.
"""

from __future__ import annotations

import logging
import os
import uuid
from functools import lru_cache
from typing import Any

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_client():
    try:
        from supabase import Client, create_client
    except ImportError as exc:
        raise RuntimeError("supabase is not installed. Run: pip install supabase") from exc

    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_KEY", "").strip()

    if not url or not key:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_KEY must be set in .env. "
            "Use the service role key on the backend only."
        )

    client: Client = create_client(url, key)
    logger.info("[MetadataStore] Connected to Supabase: %s...", url[:40])
    return client


class MetadataStore:
    def __init__(self):
        _get_client()
        logger.info("[MetadataStore] Supabase connection verified")

    def register_document(
        self,
        user_id: str,
        filename: str,
        mime_type: str,
        size_bytes: int,
        chunk_count: int,
        doc_id: str | None = None,
        status: str = "processing",
    ) -> str:
        doc_id = doc_id or str(uuid.uuid4())
        client = _get_client()

        payload = {
            "doc_id": doc_id,
            "user_id": user_id,
            "filename": filename,
            "mime_type": mime_type,
            "size_bytes": int(size_bytes or 0),
            "chunk_count": int(chunk_count or 0),
            "status": status,
        }

        result = (
            client.table("rag_documents")
            .upsert(payload, on_conflict="doc_id")
            .execute()
        )

        if not result.data:
            logger.warning("[MetadataStore] register_document returned no data for doc_id=%s", doc_id)

        logger.info(
            "[MetadataStore] Registered document doc_id=%s user=%s filename=%s status=%s",
            doc_id,
            user_id,
            filename,
            status,
        )

        return doc_id

    def update_chunk_count(
        self,
        doc_id: str,
        chunk_count: int,
        status: str = "ready",
    ) -> None:
        client = _get_client()

        result = (
            client.table("rag_documents")
            .update(
                {
                    "chunk_count": int(chunk_count or 0),
                    "status": status,
                }
            )
            .eq("doc_id", doc_id)
            .execute()
        )

        if not result.data:
            logger.warning("[MetadataStore] update_chunk_count returned no data for doc_id=%s", doc_id)

        logger.info(
            "[MetadataStore] Updated document doc_id=%s chunks=%s status=%s",
            doc_id,
            chunk_count,
            status,
        )

    def mark_document_error(self, doc_id: str, error_message: str | None = None) -> None:
        client = _get_client()

        updates = {"status": "error"}

        # Only include error_message if your table has this column.
        # If you add it later, uncomment this:
        # updates["error_message"] = error_message or ""

        (
            client.table("rag_documents")
            .update(updates)
            .eq("doc_id", doc_id)
            .execute()
        )

        logger.warning("[MetadataStore] Marked document as error doc_id=%s error=%s", doc_id, error_message)

    def list_documents(self, user_id: str) -> list[dict[str, Any]]:
        client = _get_client()

        result = (
            client.table("rag_documents")
            .select("doc_id, filename, mime_type, size_bytes, chunk_count, status, uploaded_at, updated_at")
            .eq("user_id", user_id)
            .order("uploaded_at", desc=True)
            .execute()
        )

        return result.data or []

    def get_document(self, doc_id: str, user_id: str) -> dict[str, Any] | None:
        client = _get_client()

        result = (
            client.table("rag_documents")
            .select("*")
            .eq("doc_id", doc_id)
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )

        return result.data if result.data else None

    def delete_document(self, doc_id: str, user_id: str) -> bool:
        client = _get_client()

        result = (
            client.table("rag_documents")
            .delete()
            .eq("doc_id", doc_id)
            .eq("user_id", user_id)
            .execute()
        )

        deleted = bool(result.data)

        if deleted:
            logger.info("[MetadataStore] Deleted document doc_id=%s user=%s", doc_id, user_id)
        else:
            logger.warning("[MetadataStore] Delete returned no rows doc_id=%s user=%s", doc_id, user_id)

        return deleted

    def create_session(self, user_id: str, title: str = "New conversation") -> str:
        client = _get_client()
        session_id = str(uuid.uuid4())

        (
            client.table("chat_sessions")
            .insert(
                {
                    "session_id": session_id,
                    "user_id": user_id,
                    "title": title,
                }
            )
            .execute()
        )

        logger.info("[MetadataStore] Created session session_id=%s user=%s", session_id, user_id)
        return session_id

    def update_session(
        self,
        session_id: str,
        last_intent: str | None = None,
        turn_count: int | None = None,
        title: str | None = None,
    ) -> None:
        updates: dict[str, Any] = {}

        if last_intent is not None:
            updates["last_intent"] = last_intent

        if turn_count is not None:
            updates["turn_count"] = int(turn_count)

        if title is not None:
            updates["title"] = title

        if not updates:
            return

        client = _get_client()

        (
            client.table("chat_sessions")
            .update(updates)
            .eq("session_id", session_id)
            .execute()
        )

    def list_sessions(self, user_id: str) -> list[dict[str, Any]]:
        client = _get_client()

        result = (
            client.table("chat_sessions")
            .select("session_id, title, last_intent, turn_count, created_at, updated_at")
            .eq("user_id", user_id)
            .order("updated_at", desc=True)
            .execute()
        )

        return result.data or []

    def save_message(
        self,
        session_id: str,
        user_id: str,
        role: str,
        content: str,
        intent: str | None = None,
    ) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("role must be either 'user' or 'assistant'")

        client = _get_client()

        (
            client.table("chat_messages")
            .insert(
                {
                    "session_id": session_id,
                    "user_id": user_id,
                    "role": role,
                    "content": content,
                    "intent": intent,
                }
            )
            .execute()
        )

    def get_messages(
        self,
        session_id: str,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        client = _get_client()

        result = (
            client.table("chat_messages")
            .select("role, content, intent, created_at")
            .eq("session_id", session_id)
            .order("created_at", desc=False)
            .limit(int(limit or 50))
            .execute()
        )

        return result.data or []