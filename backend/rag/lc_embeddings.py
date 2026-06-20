"""
lc_embeddings.py

LangChain-compatible embeddings wrapper around local SentenceTransformer.
"""

from __future__ import annotations

from langchain_core.embeddings import Embeddings

from rag.embedder import embed_query, embed_texts


class LocalSentenceTransformerEmbeddings(Embeddings):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return embed_texts(texts)

    def embed_query(self, text: str) -> list[float]:
        return embed_query(text)