"""
FastAPI gateway — main application.

Endpoints:
  POST /chat          → SSE stream
  POST /chat/sync     → Full JSON response
  GET  /session/{id}  → Session metadata lookup
  POST /session/new   → Generate a fresh session ID
  GET  /health        → Health check

RAG Endpoints:
  POST   /rag/upload     → Upload document to Pinecone using LangChain
  POST   /rag/query      → Query documents using LangChain RAG
  DELETE /rag/delete     → Delete document
  GET    /rag/documents  → List uploaded documents

Run locally:
  uvicorn main:app --reload --port 8000
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import uuid as _uuid
from contextlib import asynccontextmanager

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from orchestrator import get_session, new_session_id, run, stream
from schemas import (
    ChatRequest,
    ChatStreamChunk,
    ChatSyncResponse,
    HealthResponse,
    SessionResponse,
)

# RAG imports
from rag.parser import parse_document
from rag.metadata_store import MetadataStore
from rag.pinecone_client import delete_document as pc_delete
from rag.lc_rag import upsert_document_pages, rag_query_chain

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Lifespan
# ──────────────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=== Multimodal AI Gateway starting ===")
    logger.info(f"n8n base url : {os.getenv('N8N_BASE_URL', 'NOT SET')}")
    logger.info(f"Groq key     : {'SET' if os.getenv('GROQ_API_KEY') else 'NOT SET'}")
    logger.info(f"Gemini key   : {'SET' if os.getenv('GEMINI_API_KEY') else 'NOT SET'}")
    logger.info(f"Pinecone key : {'SET' if os.getenv('PINECONE_API_KEY') else 'NOT SET'}")
    logger.info(f"Supabase url : {'SET' if os.getenv('SUPABASE_URL') else 'NOT SET'}")
    logger.info(f"RAG index    : {os.getenv('PINECONE_INDEX_NAME', 'NOT SET')}")
    yield
    logger.info("=== Gateway shutting down ===")


# ──────────────────────────────────────────────────────────────────────────────
# App
# ──────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Multimodal AI Gateway",
    version="1.0.0",
    lifespan=lifespan,
    description=(
        "FastAPI gateway for agents, image/video workflows, RAG upload/chat/delete, "
        "and tool automation integrations."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ──────────────────────────────────────────────────────────────────────────────
# SSE helpers
# ──────────────────────────────────────────────────────────────────────────────

def _sse_line(chunk: ChatStreamChunk) -> str:
    payload = json.dumps(
        {
            "event": chunk.event,
            "data": chunk.data,
            "session_id": chunk.session_id,
        },
        ensure_ascii=False,
    )
    return f"data: {payload}\n\n"


async def _sse_generator(user_id: str, session_id: str, message: str):
    try:
        async for chunk in stream(user_id, session_id, message):
            yield _sse_line(chunk)

    except Exception as exc:
        logger.exception(f"[Gateway] SSE error: {exc}")
        yield _sse_line(
            ChatStreamChunk(
                event="error",
                data="Internal server error",
                session_id=session_id,
            )
        )


# ──────────────────────────────────────────────────────────────────────────────
# Chat Routes
# ──────────────────────────────────────────────────────────────────────────────

@app.post("/chat", tags=["chat"], summary="Chat — SSE streaming")
async def chat_stream(req: ChatRequest):
    if not req.stream:
        return await chat_sync(req)

    return StreamingResponse(
        _sse_generator(req.user_id, req.session_id, req.message),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.post(
    "/chat/sync",
    response_model=ChatSyncResponse,
    tags=["chat"],
    summary="Chat — sync JSON",
)
async def chat_sync(req: ChatRequest):
    try:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            run,
            req.user_id,
            req.session_id,
            req.message,
        )

    except Exception as exc:
        logger.exception(f"[Gateway] Sync error: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


# ──────────────────────────────────────────────────────────────────────────────
# Session Routes
# ──────────────────────────────────────────────────────────────────────────────

@app.post("/session/new", tags=["session"], summary="Generate a new session ID")
async def create_session() -> dict:
    return {"session_id": new_session_id()}


@app.get(
    "/session/{session_id}",
    response_model=SessionResponse,
    tags=["session"],
    summary="Get session metadata",
)
async def get_session_info(session_id: str, user_id: str) -> SessionResponse:
    return get_session(user_id, session_id)


# ──────────────────────────────────────────────────────────────────────────────
# Health Route
# ──────────────────────────────────────────────────────────────────────────────

@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["system"],
    summary="Health check",
)
async def health() -> HealthResponse:
    checks: dict[str, bool] = {}

    checks["groq_key"] = bool(os.getenv("GROQ_API_KEY"))
    checks["gemini_key"] = bool(os.getenv("GEMINI_API_KEY"))
    checks["pinecone_key"] = bool(os.getenv("PINECONE_API_KEY"))
    checks["supabase_url"] = bool(os.getenv("SUPABASE_URL"))
    checks["supabase_key"] = bool(os.getenv("SUPABASE_KEY"))
    checks["langsmith"] = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"

    n8n_base = os.getenv("N8N_BASE_URL", "http://localhost:5678")

    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{n8n_base}/healthz")
            checks["n8n"] = resp.status_code < 400
    except Exception:
        checks["n8n"] = False

    required_checks = [
        checks["groq_key"],
        checks["pinecone_key"],
        checks["supabase_url"],
        checks["supabase_key"],
    ]

    return HealthResponse(
        status="ok" if all(required_checks) else "degraded",
        checks=checks,
    )


# ──────────────────────────────────────────────────────────────────────────────
# RAG setup
# ──────────────────────────────────────────────────────────────────────────────

_meta_store = MetadataStore()

_ALLOWED_MIME = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/plain",
}

_ALLOWED_EXT = {
    ".pdf",
    ".docx",
    ".xlsx",
    ".pptx",
    ".txt",
}


def _mark_doc_error(doc_id: str, error: str):
    try:
        if hasattr(_meta_store, "mark_document_error"):
            _meta_store.mark_document_error(doc_id, error)
        else:
            _meta_store.update_chunk_count(doc_id, 0, status="error")
    except Exception as meta_exc:
        logger.error(f"[RAG] Failed to mark document error: {meta_exc}")


# ──────────────────────────────────────────────────────────────────────────────
# RAG Upload
# ──────────────────────────────────────────────────────────────────────────────

@app.post(
    "/rag/upload",
    tags=["rag"],
    summary="Upload a document to the knowledge base using LangChain",
)
async def rag_upload(
    user_id: str = Form(...),
    session_id: str = Form(default=""),
    file: UploadFile = File(...),
):
    ext = os.path.splitext(file.filename or "")[1].lower()

    if file.content_type not in _ALLOWED_MIME and ext not in _ALLOWED_EXT:
        raise HTTPException(
            status_code=415,
            detail=(
                f"Unsupported file type '{file.content_type}'. "
                "Allowed: PDF, DOCX, XLSX, PPTX, TXT"
            ),
        )

    raw_bytes = await file.read()

    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    content_b64 = base64.b64encode(raw_bytes).decode("utf-8")
    size_bytes = len(raw_bytes)
    filename = file.filename or f"upload_{_uuid.uuid4()}{ext}"
    mime_type = file.content_type or "application/octet-stream"
    doc_id = str(_uuid.uuid4())

    logger.info(
        f"[RAG Upload] user={user_id} session={session_id} "
        f"file={filename} size={size_bytes} bytes"
    )

    try:
        _meta_store.register_document(
            user_id=user_id,
            filename=filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            chunk_count=0,
            doc_id=doc_id,
            status="processing",
        )

        def _process():
            pages = parse_document(
                content_base64=content_b64,
                mime_type=mime_type,
                filename=filename,
            )

            if not pages:
                return {
                    "success": False,
                    "error": "Could not extract text from document",
                    "doc_id": doc_id,
                }

            result = upsert_document_pages(
                pages=pages,
                doc_id=doc_id,
                filename=filename,
                mime_type=mime_type,
                user_id=user_id,
            )

            if not result.get("success"):
                return {
                    "success": False,
                    "error": result.get("error", "Failed to upsert document"),
                    "doc_id": doc_id,
                }

            chunk_count = int(result.get("chunk_count", 0))

            _meta_store.update_chunk_count(
                doc_id=doc_id,
                chunk_count=chunk_count,
                status="ready",
            )

            return {
                "success": True,
                "doc_id": doc_id,
                "filename": filename,
                "mime_type": mime_type,
                "size_bytes": size_bytes,
                "chunk_count": chunk_count,
                "page_count": len(pages),
                "namespace": result.get("namespace", f"user_{user_id}"),
                "message": (
                    f"'{filename}' uploaded successfully. "
                    f"{len(pages)} page(s) converted into {chunk_count} LangChain chunks."
                ),
            }

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, _process)

        if not result.get("success"):
            _mark_doc_error(doc_id, result.get("error", "Unknown upload error"))
            raise HTTPException(status_code=422, detail=result.get("error"))

        return result

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception(f"[RAG Upload] Failed for {filename}: {exc}")
        _mark_doc_error(doc_id, str(exc))
        raise HTTPException(status_code=500, detail=str(exc))


# ──────────────────────────────────────────────────────────────────────────────
# RAG Query
# ──────────────────────────────────────────────────────────────────────────────

@app.post(
    "/rag/query",
    tags=["rag"],
    summary="Query the knowledge base using LangChain RAG",
)
async def rag_query(payload: dict):
    user_id = payload.get("user_id")
    query = payload.get("query")

    retrieve_top_k = int(
        payload.get("retrieve_top_k")
        or os.getenv("RAG_RETRIEVE_TOP_K", "20")
    )

    final_top_k = int(
        payload.get("top_k")
        or os.getenv("RAG_FINAL_TOP_K", "7")
    )

    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")

    if not query:
        raise HTTPException(status_code=400, detail="query is required")

    try:
        def _run_rag():
            return rag_query_chain(
                query=query,
                user_id=user_id,
                retrieve_top_k=retrieve_top_k,
                final_top_k=final_top_k,
            )

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, _run_rag)

        return {
            **result,
            "namespace": f"user_{user_id}",
        }

    except Exception as exc:
        logger.exception(f"[RAG Query] Failed: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


# ──────────────────────────────────────────────────────────────────────────────
# RAG Delete
# ──────────────────────────────────────────────────────────────────────────────
@app.delete(
    "/rag/delete",
    tags=["rag"],
    summary="Delete one, many, or all documents from the knowledge base",
)
async def rag_delete(payload: dict):
    user_id = payload.get("user_id")
    doc_id = payload.get("doc_id")
    filename = payload.get("filename")

    doc_ids = payload.get("doc_ids") or []
    filenames = payload.get("filenames") or []
    delete_all = bool(payload.get("delete_all", False))

    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")

    try:
        documents = _meta_store.list_documents(user_id)

        if not documents:
            return {
                "success": True,
                "user_id": user_id,
                "deleted": [],
                "failed": [],
                "message": "No documents found for this user.",
            }

        docs_to_delete = []

        if delete_all:
            docs_to_delete = documents

        else:
            if doc_id:
                doc_ids.append(doc_id)

            if filename:
                filenames.append(filename)

            doc_ids = [str(x).strip() for x in doc_ids if str(x).strip()]
            filenames = [str(x).strip().lower() for x in filenames if str(x).strip()]

            for doc in documents:
                current_doc_id = str(doc.get("doc_id", "")).strip()
                current_filename = str(doc.get("filename", "")).strip().lower()

                if current_doc_id in doc_ids or current_filename in filenames:
                    docs_to_delete.append(doc)

        if not docs_to_delete:
            return {
                "success": False,
                "user_id": user_id,
                "deleted": [],
                "failed": [],
                "available_documents": documents,
                "message": (
                    "No matching document found. Provide a valid doc_id, filename, "
                    "doc_ids, filenames, or delete_all=true."
                ),
            }

        def _delete_many():
            deleted = []
            failed = []

            for doc in docs_to_delete:
                current_doc_id = doc.get("doc_id")
                current_filename = doc.get("filename")

                try:
                    pinecone_result = pc_delete(current_doc_id, user_id)
                    meta_deleted = _meta_store.delete_document(current_doc_id, user_id)

                    deleted.append(
                        {
                            "doc_id": current_doc_id,
                            "filename": current_filename,
                            "metadata_deleted": bool(meta_deleted),
                            "pinecone_result": pinecone_result,
                        }
                    )

                except Exception as exc:
                    failed.append(
                        {
                            "doc_id": current_doc_id,
                            "filename": current_filename,
                            "error": str(exc),
                        }
                    )

            return deleted, failed

        loop = asyncio.get_event_loop()
        deleted, failed = await loop.run_in_executor(None, _delete_many)

        return {
            "success": len(failed) == 0,
            "user_id": user_id,
            "deleted_count": len(deleted),
            "failed_count": len(failed),
            "deleted": deleted,
            "failed": failed,
            "message": f"Deleted {len(deleted)} document(s). Failed: {len(failed)}.",
        }

    except Exception as exc:
        logger.exception(f"[RAG Delete] Failed for user_id={user_id}: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))
    
# ──────────────────────────────────────────────────────────────────────────────
# RAG Documents
# ──────────────────────────────────────────────────────────────────────────────


@app.get(
    "/rag/documents",
    tags=["rag"],
    summary="List all documents uploaded by a user",
)
async def rag_list_documents(user_id: str):
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")

    try:
        documents = _meta_store.list_documents(user_id)

        return {
            "success": True,
            "user_id": user_id,
            "documents": documents,
            "total": len(documents),
            "message": (
                f"Found {len(documents)} document(s) for user '{user_id}'."
                if documents
                else f"No documents found for user '{user_id}'."
            ),
        }

    except Exception as exc:
        logger.exception(f"[RAG List] Failed for user={user_id}: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))
    