"""
embedder.py

Local embedding generation using SentenceTransformers.

Default:
  Model: all-MiniLM-L6-v2
  Dims: 384

Your Pinecone index dimension must match this embedding dimension.
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache

logger = logging.getLogger(__name__)

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "64"))
EMBEDDING_DIMS = int(os.getenv("EMBEDDING_DIMS", "384"))


@lru_cache(maxsize=1)
def _load_model():
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError(
            "sentence-transformers is not installed. "
            "Run: pip install sentence-transformers"
        ) from exc

    logger.info("[Embedder] Loading SentenceTransformer model: %s", MODEL_NAME)

    model = SentenceTransformer(MODEL_NAME)
    actual_dims = int(model.get_embedding_dimension())

    if actual_dims != EMBEDDING_DIMS:
        raise RuntimeError(
            f"Embedding dimension mismatch. Model '{MODEL_NAME}' outputs "
            f"{actual_dims} dims, but EMBEDDING_DIMS={EMBEDDING_DIMS}. "
            "Update EMBEDDING_DIMS and your Pinecone index dimension."
        )

    logger.info("[Embedder] Model loaded successfully. dims=%s", actual_dims)
    return model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Embed multiple text chunks.

    Returns:
        list of vectors.
    """
    clean_texts = [(text or "").strip() for text in texts if (text or "").strip()]

    if not clean_texts:
        return []

    model = _load_model()
    embeddings: list[list[float]] = []

    for start in range(0, len(clean_texts), BATCH_SIZE):
        batch = clean_texts[start : start + BATCH_SIZE]

        vectors = model.encode(
            batch,
            batch_size=BATCH_SIZE,
            show_progress_bar=False,
            normalize_embeddings=True,
        )

        embeddings.extend(vectors.tolist())

    logger.info("[Embedder] Embedded %s texts", len(clean_texts))
    return embeddings


def embed_query(query: str) -> list[float]:
    query = (query or "").strip()

    if not query:
        return []

    vectors = embed_texts([query])
    return vectors[0] if vectors else []