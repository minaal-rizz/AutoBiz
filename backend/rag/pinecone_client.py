"""
pinecone_client.py

Pinecone operations for the RAG pipeline.

Namespace strategy:
  user namespace = user_{user_id}

Vector metadata includes:
  doc_id, filename, mime_type, user_id, page, chunk_index, text
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

logger = logging.getLogger(__name__)

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "autobiz-rag")
PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws")
PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1")
EMBEDDING_DIMS = int(os.getenv("EMBEDDING_DIMS", "384"))
PINECONE_METRIC = os.getenv("PINECONE_METRIC", "cosine")

_index = None


def _namespace(user_id: str) -> str:
    safe_user = str(user_id or "anonymous").strip().replace(" ", "_")
    return f"user_{safe_user}"


def _get_index():
    global _index

    if _index is not None:
        return _index

    if not PINECONE_API_KEY:
        raise RuntimeError("PINECONE_API_KEY is missing from .env")

    try:
        from pinecone import Pinecone, ServerlessSpec
    except ImportError as exc:
        raise RuntimeError(
            "pinecone is not installed. Run: pip install pinecone"
        ) from exc

    pc = Pinecone(api_key=PINECONE_API_KEY)

    existing_indexes = pc.list_indexes()
    existing_names = []

    for item in existing_indexes:
        if isinstance(item, str):
            existing_names.append(item)
        elif hasattr(item, "name"):
            existing_names.append(item.name)
        elif isinstance(item, dict) and "name" in item:
            existing_names.append(item["name"])

    if PINECONE_INDEX_NAME not in existing_names:
        logger.info(
            "[Pinecone] Creating index %s dims=%s metric=%s cloud=%s region=%s",
            PINECONE_INDEX_NAME,
            EMBEDDING_DIMS,
            PINECONE_METRIC,
            PINECONE_CLOUD,
            PINECONE_REGION,
        )

        pc.create_index(
            name=PINECONE_INDEX_NAME,
            dimension=EMBEDDING_DIMS,
            metric=PINECONE_METRIC,
            spec=ServerlessSpec(
                cloud=PINECONE_CLOUD,
                region=PINECONE_REGION,
            ),
        )

        while True:
            description = pc.describe_index(PINECONE_INDEX_NAME)
            status = getattr(description, "status", None)

            ready = False
            if isinstance(status, dict):
                ready = bool(status.get("ready"))
            elif hasattr(status, "ready"):
                ready = bool(status.ready)

            if ready:
                break

            logger.info("[Pinecone] Waiting for index to be ready...")
            time.sleep(2)

    _index = pc.Index(PINECONE_INDEX_NAME)
    logger.info("[Pinecone] Connected to index %s", PINECONE_INDEX_NAME)
    return _index


def _response_to_dict(response: Any) -> dict[str, Any]:
    if response is None:
        return {}

    if isinstance(response, dict):
        return response

    if hasattr(response, "to_dict"):
        return response.to_dict()

    if hasattr(response, "__dict__"):
        return response.__dict__

    return {}


def upsert_chunks(
    chunks: list[dict[str, Any]],
    embeddings: list[list[float]],
    user_id: str,
) -> dict[str, Any]:
    if not chunks:
        return {"upserted_count": 0, "doc_id": ""}

    if not embeddings:
        return {"upserted_count": 0, "doc_id": chunks[0].get("doc_id", "")}

    if len(chunks) != len(embeddings):
        raise ValueError(
            f"chunks and embeddings length mismatch: {len(chunks)} != {len(embeddings)}"
        )

    index = _get_index()
    namespace = _namespace(user_id)

    vectors: list[dict[str, Any]] = []

    for chunk, embedding in zip(chunks, embeddings):
        if len(embedding) != EMBEDDING_DIMS:
            raise ValueError(
                f"Embedding dimension mismatch. Expected {EMBEDDING_DIMS}, got {len(embedding)}"
            )

        text = chunk.get("text", "")

        vectors.append(
            {
                "id": chunk["chunk_id"],
                "values": embedding,
                "metadata": {
                    "doc_id": chunk["doc_id"],
                    "filename": chunk["filename"],
                    "mime_type": chunk["mime_type"],
                    "user_id": chunk["user_id"],
                    "page": int(chunk.get("page") or 1),
                    "chunk_index": int(chunk.get("chunk_index") or 0),
                    "text": text[:38000],
                },
            }
        )

    batch_size = int(os.getenv("PINECONE_UPSERT_BATCH_SIZE", "100"))
    total = 0

    for start in range(0, len(vectors), batch_size):
        batch = vectors[start : start + batch_size]
        response = index.upsert(vectors=batch, namespace=namespace)
        response_dict = _response_to_dict(response)
        total += int(response_dict.get("upserted_count", len(batch)))

    doc_id = chunks[0].get("doc_id", "")

    logger.info(
        "[Pinecone] Upserted %s vectors | doc_id=%s namespace=%s",
        total,
        doc_id,
        namespace,
    )

    return {
        "upserted_count": total,
        "doc_id": doc_id,
        "namespace": namespace,
    }


def query_chunks(
    query_embedding: list[float],
    user_id: str,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    if not query_embedding:
        return []

    if len(query_embedding) != EMBEDDING_DIMS:
        raise ValueError(
            f"Query embedding dimension mismatch. Expected {EMBEDDING_DIMS}, got {len(query_embedding)}"
        )

    top_k = max(1, min(int(top_k or 5), 20))

    index = _get_index()
    namespace = _namespace(user_id)

    response = index.query(
        vector=query_embedding,
        top_k=top_k,
        namespace=namespace,
        include_metadata=True,
    )

    response_dict = _response_to_dict(response)
    matches_raw = response_dict.get("matches", [])

    matches: list[dict[str, Any]] = []

    for match in matches_raw:
        if not isinstance(match, dict):
            match = _response_to_dict(match)

        metadata = match.get("metadata", {}) or {}

        matches.append(
            {
                "chunk_id": match.get("id", ""),
                "score": round(float(match.get("score", 0.0)), 4),
                "text": metadata.get("text", ""),
                "doc_id": metadata.get("doc_id", ""),
                "filename": metadata.get("filename", ""),
                "mime_type": metadata.get("mime_type", ""),
                "page": metadata.get("page", 0),
                "chunk_index": metadata.get("chunk_index", 0),
                "metadata": metadata,
            }
        )

    logger.info(
        "[Pinecone] Query namespace=%s top_k=%s matches=%s best=%s",
        namespace,
        top_k,
        len(matches),
        matches[0]["score"] if matches else "n/a",
    )

    return matches


def delete_document(doc_id: str, user_id: str) -> dict[str, Any]:
    if not doc_id:
        return {"deleted_count": 0, "doc_id": doc_id, "error": "doc_id is required"}

    index = _get_index()
    namespace = _namespace(user_id)

    # Preferred path: delete by metadata filter.
    try:
        index.delete(
            filter={"doc_id": {"$eq": doc_id}},
            namespace=namespace,
        )

        logger.info(
            "[Pinecone] Delete by filter requested | doc_id=%s namespace=%s",
            doc_id,
            namespace,
        )

        return {
            "deleted_count": -1,
            "doc_id": doc_id,
            "namespace": namespace,
            "message": "Delete by metadata filter requested successfully.",
        }

    except Exception as filter_exc:
        logger.warning(
            "[Pinecone] Delete by filter failed for doc_id=%s. Falling back. Error=%s",
            doc_id,
            filter_exc,
        )

    # Fallback path: query filtered IDs, then delete by IDs.
    try:
        dummy_vector = [0.0] * EMBEDDING_DIMS

        response = index.query(
            vector=dummy_vector,
            top_k=10000,
            namespace=namespace,
            filter={"doc_id": {"$eq": doc_id}},
            include_metadata=False,
        )

        response_dict = _response_to_dict(response)
        matches = response_dict.get("matches", [])

        ids = []
        for match in matches:
            if not isinstance(match, dict):
                match = _response_to_dict(match)

            match_id = match.get("id")
            if match_id:
                ids.append(match_id)

        if not ids:
            logger.warning(
                "[Pinecone] No vectors found for doc_id=%s namespace=%s",
                doc_id,
                namespace,
            )
            return {
                "deleted_count": 0,
                "doc_id": doc_id,
                "namespace": namespace,
            }

        batch_size = 1000

        for start in range(0, len(ids), batch_size):
            batch = ids[start : start + batch_size]
            index.delete(ids=batch, namespace=namespace)

        logger.info(
            "[Pinecone] Deleted %s vectors | doc_id=%s namespace=%s",
            len(ids),
            doc_id,
            namespace,
        )

        return {
            "deleted_count": len(ids),
            "doc_id": doc_id,
            "namespace": namespace,
        }

    except Exception as exc:
        logger.exception("[Pinecone] Delete failed | doc_id=%s error=%s", doc_id, exc)
        return {
            "deleted_count": 0,
            "doc_id": doc_id,
            "namespace": namespace,
            "error": str(exc),
        }


def list_documents(user_id: str) -> list[dict[str, Any]]:
    """
    Optional Pinecone-only document listing.

    Your app should normally use Supabase MetadataStore.list_documents().
    """
    index = _get_index()
    namespace = _namespace(user_id)

    try:
        response = index.query(
            vector=[0.0] * EMBEDDING_DIMS,
            top_k=10000,
            namespace=namespace,
            include_metadata=True,
        )

        response_dict = _response_to_dict(response)
        matches = response_dict.get("matches", [])

        docs: dict[str, dict[str, Any]] = {}

        for match in matches:
            if not isinstance(match, dict):
                match = _response_to_dict(match)

            metadata = match.get("metadata", {}) or {}
            doc_id = metadata.get("doc_id")

            if not doc_id:
                continue

            if doc_id not in docs:
                docs[doc_id] = {
                    "doc_id": doc_id,
                    "filename": metadata.get("filename", ""),
                    "mime_type": metadata.get("mime_type", ""),
                    "chunk_count": 0,
                }

            docs[doc_id]["chunk_count"] += 1

        return list(docs.values())

    except Exception as exc:
        logger.exception("[Pinecone] List documents failed for user=%s: %s", user_id, exc)
        return []