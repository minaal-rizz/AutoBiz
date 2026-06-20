"""
langchain_rag.py

LangChain-powered RAG pipeline.

Upload:
  parsed pages
  → LangChain Documents
  → RecursiveCharacterTextSplitter
  → PineconeVectorStore.add_documents

Query:
  PineconeVectorStore.similarity_search_with_score
  → optional reranker
  → Groq final answer
  → references with document, page, and actual text
"""

from __future__ import annotations

import json
import logging
import os
from functools import lru_cache
from typing import Any

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag.lc_embeddings import LocalSentenceTransformerEmbeddings
from rag.pinecone_client import _get_index, _namespace

logger = logging.getLogger(__name__)


LC_CHUNK_SIZE = int(os.getenv("LC_CHUNK_SIZE", "1200"))
LC_CHUNK_OVERLAP = int(os.getenv("LC_CHUNK_OVERLAP", "200"))

RAG_RETRIEVE_TOP_K = int(os.getenv("RAG_RETRIEVE_TOP_K", "20"))
RAG_FINAL_TOP_K = int(os.getenv("RAG_FINAL_TOP_K", "5"))

RERANKER_ENABLED = os.getenv("RERANKER_ENABLED", "true").lower() == "true"


RAG_SYSTEM_PROMPT = """
You are a careful RAG assistant.

Use ONLY the provided context to answer the user's question.
Do not invent facts.

Return valid JSON only with this exact shape:
{
  "answer": "final answer here",
  "references": [
    {
      "document": "document filename",
      "page": 1,
      "text": "actual supporting text copied from the context"
    }
  ]
}

Rules:
- Do not include similarity scores in references.
- Every reference must include document, page, and actual supporting text.
- If the answer is not available in the context, say:
  "The uploaded documents do not contain enough information to answer this."
- Keep the answer clear and useful.
"""


@lru_cache(maxsize=1)
def get_embeddings() -> LocalSentenceTransformerEmbeddings:
    return LocalSentenceTransformerEmbeddings()


def get_vectorstore(user_id: str) -> PineconeVectorStore:
    index = _get_index()
    namespace = _namespace(user_id)

    return PineconeVectorStore(
        index=index,
        embedding=get_embeddings(),
        namespace=namespace,
        text_key="text",
    )


def get_splitter() -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=LC_CHUNK_SIZE,
        chunk_overlap=LC_CHUNK_OVERLAP,
        separators=[
            "\n\n",
            "\n",
            ". ",
            "? ",
            "! ",
            " ",
            "",
        ],
    )


def pages_to_documents(
    pages: list[dict[str, Any]],
    doc_id: str,
    filename: str,
    mime_type: str,
    user_id: str,
) -> list[Document]:
    documents: list[Document] = []

    for page_obj in pages:
        text = (page_obj.get("text") or "").strip()
        page_num = int(page_obj.get("page") or 1)

        if not text:
            continue

        documents.append(
            Document(
                page_content=text,
                metadata={
                    "doc_id": doc_id,
                    "filename": filename,
                    "mime_type": mime_type,
                    "user_id": user_id,
                    "page": page_num,
                },
            )
        )

    return documents


def split_documents(documents: list[Document]) -> tuple[list[Document], list[str]]:
    splitter = get_splitter()
    chunks = splitter.split_documents(documents)

    ids: list[str] = []

    for index, chunk in enumerate(chunks):
        doc_id = chunk.metadata.get("doc_id", "unknown_doc")
        page = chunk.metadata.get("page", 1)

        chunk_id = f"{doc_id}::{page}::{index}"

        chunk.metadata["chunk_id"] = chunk_id
        chunk.metadata["chunk_index"] = index

        ids.append(chunk_id)

    return chunks, ids


def upsert_document_pages(
    pages: list[dict[str, Any]],
    doc_id: str,
    filename: str,
    mime_type: str,
    user_id: str,
) -> dict[str, Any]:
    documents = pages_to_documents(
        pages=pages,
        doc_id=doc_id,
        filename=filename,
        mime_type=mime_type,
        user_id=user_id,
    )

    if not documents:
        return {
            "success": False,
            "error": "No text extracted from document.",
            "doc_id": doc_id,
            "chunk_count": 0,
        }

    chunks, ids = split_documents(documents)

    if not chunks:
        return {
            "success": False,
            "error": "No chunks produced from document.",
            "doc_id": doc_id,
            "chunk_count": 0,
        }

    vectorstore = get_vectorstore(user_id)
    vectorstore.add_documents(documents=chunks, ids=ids)

    logger.info(
        "[LangChain RAG] Upserted doc_id=%s chunks=%s user=%s",
        doc_id,
        len(chunks),
        user_id,
    )

    return {
        "success": True,
        "doc_id": doc_id,
        "chunk_count": len(chunks),
        "upserted_count": len(chunks),
        "namespace": _namespace(user_id),
    }


def search_documents(
    query: str,
    user_id: str,
    retrieve_top_k: int | None = None,
) -> list[dict[str, Any]]:
    retrieve_top_k = retrieve_top_k or RAG_RETRIEVE_TOP_K

    vectorstore = get_vectorstore(user_id)

    results = vectorstore.similarity_search_with_score(
        query=query,
        k=retrieve_top_k,
    )

    matches: list[dict[str, Any]] = []

    for doc, score in results:
        metadata = doc.metadata or {}

        matches.append(
            {
                "text": doc.page_content,
                "score": float(score),
                "doc_id": metadata.get("doc_id", ""),
                "filename": metadata.get("filename", ""),
                "mime_type": metadata.get("mime_type", ""),
                "page": metadata.get("page", "Unknown"),
                "chunk_id": metadata.get("chunk_id", ""),
                "chunk_index": metadata.get("chunk_index", 0),
                "metadata": metadata,
            }
        )

    logger.info(
        "[LangChain RAG] Search user=%s query='%s' matches=%s",
        user_id,
        query[:80],
        len(matches),
    )

    return matches


@lru_cache(maxsize=1)
def get_reranker():
    from sentence_transformers import CrossEncoder

    model_name = os.getenv(
        "RERANKER_MODEL",
        "cross-encoder/ms-marco-MiniLM-L-6-v2",
    )

    logger.info("[LangChain RAG] Loading reranker: %s", model_name)
    return CrossEncoder(model_name)


def rerank_matches(
    query: str,
    matches: list[dict[str, Any]],
    top_n: int | None = None,
) -> list[dict[str, Any]]:
    top_n = top_n or RAG_FINAL_TOP_K

    if not matches:
        return []

    if not RERANKER_ENABLED:
        return matches[:top_n]

    try:
        reranker = get_reranker()

        pairs = [
            [query, match.get("text", "")]
            for match in matches
            if match.get("text")
        ]

        if not pairs:
            return matches[:top_n]

        scores = reranker.predict(pairs)

        reranked: list[dict[str, Any]] = []
        score_index = 0

        for match in matches:
            if not match.get("text"):
                continue

            item = dict(match)
            item["rerank_score"] = float(scores[score_index])
            reranked.append(item)
            score_index += 1

        reranked.sort(key=lambda item: item.get("rerank_score", 0.0), reverse=True)

        return reranked[:top_n]

    except Exception as exc:
        logger.exception("[LangChain RAG] Reranker failed: %s", exc)
        return matches[:top_n]


def format_context(matches: list[dict[str, Any]]) -> str:
    blocks: list[str] = []

    for idx, match in enumerate(matches, start=1):
        filename = match.get("filename", "Unknown document")
        page = match.get("page", "Unknown")
        text = match.get("text", "")

        blocks.append(
            f"[Source {idx}]\n"
            f"Document: {filename}\n"
            f"Page: {page}\n"
            f"Text:\n{text}"
        )

    return "\n\n---\n\n".join(blocks)


def generate_answer(
    query: str,
    matches: list[dict[str, Any]],
) -> dict[str, Any]:
    if not matches:
        return {
            "answer": "I could not find relevant information in the uploaded documents.",
            "references": [],
        }

    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        temperature=0,
        model_kwargs={"response_format": {"type": "json_object"}},
    )

    context = format_context(matches)

    user_prompt = (
        f"User question:\n{query}\n\n"
        f"Context:\n{context}\n\n"
        "Answer using only this context."
    )

    try:
        response = llm.invoke(
            [
                SystemMessage(content=RAG_SYSTEM_PROMPT),
                HumanMessage(content=user_prompt),
            ]
        )

        parsed = json.loads(response.content)

        answer = parsed.get("answer") or ""
        references = parsed.get("references") or []

        if not isinstance(references, list):
            references = []

        return {
            "answer": answer,
            "references": clean_references(references),
        }

    except Exception as exc:
        logger.exception("[LangChain RAG] Groq answer generation failed: %s", exc)

        return {
            "answer": (
                "I found relevant chunks, but Groq answer generation failed. "
                "Here are the strongest references I found."
            ),
            "references": [
                {
                    "document": match.get("filename", "Unknown document"),
                    "page": match.get("page", "Unknown"),
                    "text": match.get("text", "")[:1200],
                }
                for match in matches[:RAG_FINAL_TOP_K]
            ],
        }


def clean_references(references: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []

    for ref in references:
        cleaned.append(
            {
                "document": ref.get("document") or ref.get("filename") or "Unknown document",
                "page": ref.get("page", "Unknown"),
                "text": ref.get("text", ""),
            }
        )

    return cleaned


def rag_query_chain(
    query: str,
    user_id: str,
    retrieve_top_k: int | None = None,
    final_top_k: int | None = None,
) -> dict[str, Any]:
    retrieve_top_k = retrieve_top_k or RAG_RETRIEVE_TOP_K
    final_top_k = final_top_k or RAG_FINAL_TOP_K

    initial_matches = search_documents(
        query=query,
        user_id=user_id,
        retrieve_top_k=retrieve_top_k,
    )

    final_matches = rerank_matches(
        query=query,
        matches=initial_matches,
        top_n=final_top_k,
    )

    answer_payload = generate_answer(
        query=query,
        matches=final_matches,
    )

    return {
        "success": True,
        "query": query,
        "user_id": user_id,
        "retrieved_count": len(initial_matches),
        "reranked_count": len(final_matches),
        "answer": answer_payload.get("answer", ""),
        "references": answer_payload.get("references", []),
        "results": final_matches,
    }