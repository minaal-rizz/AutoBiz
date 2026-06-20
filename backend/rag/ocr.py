"""
ocr.py

PaddleOCR helper for RAG document parsing.

Used by parser.py when normal extracted text is empty or too short.
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import Any

logger = logging.getLogger(__name__)

OCR_ENABLED = os.getenv("OCR_ENABLED", "true").lower() == "true"


@lru_cache(maxsize=1)
def _load_ocr():
    try:
        from paddleocr import PaddleOCR
    except ImportError as exc:
        raise RuntimeError(
            "PaddleOCR is not installed. Run:\n"
            "python -m pip install paddlepaddle paddleocr"
        ) from exc

    logger.info("[OCR] Loading PaddleOCR...")

    try:
        # Works for many PaddleOCR installs
        ocr = PaddleOCR(use_angle_cls=True, lang="en")
    except TypeError:
        # Fallback for newer constructor changes
        ocr = PaddleOCR(lang="en")

    logger.info("[OCR] PaddleOCR loaded")
    return ocr


def ocr_image(image: Any) -> str:
    """
    OCR a PIL image, numpy array, or image path.

    Returns:
        Extracted text as a string.
    """
    if not OCR_ENABLED:
        return ""

    try:
        import numpy as np
        from PIL import Image

        if isinstance(image, Image.Image):
            image = np.array(image.convert("RGB"))

        ocr = _load_ocr()

        try:
            result = ocr.ocr(image, cls=True)
        except TypeError:
            result = ocr.ocr(image)

        return _extract_text_from_result(result)

    except Exception as exc:
        logger.exception("[OCR] OCR failed: %s", exc)
        return ""


def _extract_text_from_result(result: Any) -> str:
    """
    Handles common PaddleOCR result formats.

    Typical format:
      [
        [
          [box, (text, score)],
          ...
        ]
      ]
    """
    lines: list[str] = []

    if not result:
        return ""

    for page in result:
        if not page:
            continue

        for item in page:
            try:
                text = item[1][0]
                if text:
                    lines.append(str(text))
            except Exception:
                continue

    return "\n".join(lines).strip()