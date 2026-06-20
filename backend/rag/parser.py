"""
parser.py

Extracts text from uploaded documents.

Supported:
  PDF, DOCX, XLSX, PPTX, TXT

OCR mode:
  Option B / short_text_only:
    - Extract normal typed text first.
    - Run PaddleOCR only when extracted text is empty or very short.
    - DOCX embedded images are OCR'd because image text is otherwise invisible.
"""

from __future__ import annotations

import base64
import io
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

OCR_ENABLED = os.getenv("OCR_ENABLED", "true").lower() == "true"
OCR_MODE = os.getenv("OCR_MODE", "short_text_only").lower()

def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, str(default))

    try:
        return int(str(raw).strip())
    except Exception:
        logger.warning(
            "[Parser] Invalid integer env %s=%r. Using default=%s",
            name,
            raw,
            default,
        )
        return default


OCR_MIN_TEXT_CHARS = _env_int("OCR_MIN_TEXT_CHARS", 80)
OCR_RENDER_DPI = _env_int("OCR_RENDER_DPI", 200)

def _should_ocr(text: str) -> bool:
    """
    Option B:
      OCR only if normal extracted text is empty or very short.
    """
    if not OCR_ENABLED:
        return False

    if OCR_MODE not in {"short_text_only", "option_b", "auto"}:
        return False

    return len((text or "").strip()) < OCR_MIN_TEXT_CHARS


def _append_ocr_text(existing_text: str, ocr_text: str) -> str:
    existing_text = (existing_text or "").strip()
    ocr_text = (ocr_text or "").strip()

    if existing_text and ocr_text:
        return existing_text + "\n\n[OCR Text]\n" + ocr_text

    return existing_text or ocr_text


def parse_document(
    content_base64: str,
    mime_type: str,
    filename: str,
) -> list[dict[str, Any]]:
    """
    Decode a base64 file and extract text page-by-page.

    Returns:
        [
          {"page": 1, "text": "..."},
          ...
        ]
    """
    try:
        raw = base64.b64decode(content_base64)
    except Exception as exc:
        logger.exception("[Parser] Base64 decode failed for %s: %s", filename, exc)
        return []

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    mime_type = (mime_type or "").lower()

    if mime_type == "application/pdf" or ext == "pdf":
        return _parse_pdf(raw, filename)

    if (
        mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        or ext == "docx"
    ):
        return _parse_docx(raw, filename)

    if (
        mime_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        or ext == "xlsx"
    ):
        return _parse_xlsx(raw, filename)

    if (
        mime_type == "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        or ext == "pptx"
    ):
        return _parse_pptx(raw, filename)

    if mime_type == "text/plain" or ext == "txt":
        return _parse_txt(raw, filename)

    logger.warning(
        "[Parser] Unsupported file type for %s | mime=%s ext=%s",
        filename,
        mime_type,
        ext,
    )
    return []


# ──────────────────────────────────────────────────────────────────────────────
# PDF
# ──────────────────────────────────────────────────────────────────────────────

def _parse_pdf(raw: bytes, filename: str) -> list[dict[str, Any]]:
    try:
        try:
            import pymupdf
            doc = pymupdf.open(stream=raw, filetype="pdf")
        except ImportError:
            import fitz
            doc = fitz.open(stream=raw, filetype="pdf")

        pages: list[dict[str, Any]] = []

        for i, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()

            if _should_ocr(text):
                logger.info(
                    "[Parser] PDF %s page %s has short text; running OCR",
                    filename,
                    i,
                )
                ocr_text = _ocr_pdf_page(page)
                text = _append_ocr_text(text, ocr_text)

            if text.strip():
                pages.append(
                    {
                        "page": i,
                        "text": text.strip(),
                    }
                )

        logger.info("[Parser] PDF %s: extracted %s pages", filename, len(pages))
        return pages

    except Exception as exc:
        logger.exception("[Parser] PDF parse failed for %s: %s", filename, exc)
        return []


def _ocr_pdf_page(page) -> str:
    try:
        from PIL import Image
        from rag.ocr import ocr_image

        try:
            import pymupdf
            matrix = pymupdf.Matrix(OCR_RENDER_DPI / 72, OCR_RENDER_DPI / 72)
        except ImportError:
            import fitz
            matrix = fitz.Matrix(OCR_RENDER_DPI / 72, OCR_RENDER_DPI / 72)

        pix = page.get_pixmap(matrix=matrix, alpha=False)
        image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")

        return ocr_image(image)

    except Exception as exc:
        logger.exception("[Parser] PDF page OCR failed: %s", exc)
        return ""


# ──────────────────────────────────────────────────────────────────────────────
# DOCX
# ──────────────────────────────────────────────────────────────────────────────

def _parse_docx(raw: bytes, filename: str) -> list[dict[str, Any]]:
    try:
        from docx import Document
    except ImportError:
        logger.error("[Parser] python-docx not installed. Run: pip install python-docx")
        return []

    try:
        doc = Document(io.BytesIO(raw))
        parts: list[str] = []

        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                parts.append(text)

        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text and cell.text.strip()
                )
                if row_text:
                    parts.append(row_text)

        normal_text = "\n".join(parts).strip()

        # DOCX embedded images are always OCR'd if OCR is enabled,
        # because normal DOCX text extraction cannot see text inside images.
        image_ocr_parts = _ocr_docx_images(raw, filename)
        if image_ocr_parts:
            parts.extend(image_ocr_parts)

        full_text = "\n".join(parts).strip()

        logger.info("[Parser] DOCX %s: extracted %s chars", filename, len(full_text))
        return [{"page": 1, "text": full_text}] if full_text else []

    except Exception as exc:
        logger.exception("[Parser] DOCX parse failed for %s: %s", filename, exc)
        return []


def _ocr_docx_images(raw: bytes, filename: str) -> list[str]:
    if not OCR_ENABLED:
        return []

    try:
        import zipfile
        from PIL import Image
        from rag.ocr import ocr_image

        results: list[str] = []

        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            image_names = [
                name
                for name in zf.namelist()
                if name.startswith("word/media/")
                and name.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".tiff"))
            ]

            for idx, image_name in enumerate(image_names, start=1):
                try:
                    image_bytes = zf.read(image_name)
                    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
                    text = ocr_image(image)

                    if text:
                        results.append(f"[OCR Image {idx}: {image_name}]\n{text}")

                except Exception as exc:
                    logger.warning(
                        "[Parser] DOCX image OCR failed %s: %s",
                        image_name,
                        exc,
                    )

        logger.info("[Parser] DOCX %s: OCR processed %s images", filename, len(results))
        return results

    except Exception as exc:
        logger.exception("[Parser] DOCX image OCR failed for %s: %s", filename, exc)
        return []


# ──────────────────────────────────────────────────────────────────────────────
# XLSX
# ──────────────────────────────────────────────────────────────────────────────

def _parse_xlsx(raw: bytes, filename: str) -> list[dict[str, Any]]:
    try:
        import openpyxl
    except ImportError:
        logger.error("[Parser] openpyxl not installed. Run: pip install openpyxl")
        return []

    try:
        workbook = openpyxl.load_workbook(
            io.BytesIO(raw),
            read_only=True,
            data_only=True,
        )

        sheets: list[dict[str, Any]] = []

        for i, sheet_name in enumerate(workbook.sheetnames, start=1):
            worksheet = workbook[sheet_name]
            rows: list[str] = []

            for row in worksheet.iter_rows(values_only=True):
                values = [
                    str(cell).strip()
                    for cell in row
                    if cell is not None and str(cell).strip()
                ]

                if values:
                    rows.append(" | ".join(values))

            text = "\n".join(rows).strip()

            if text:
                sheets.append(
                    {
                        "page": i,
                        "text": f"[Sheet: {sheet_name}]\n{text}",
                    }
                )

        logger.info("[Parser] XLSX %s: extracted %s sheets", filename, len(sheets))
        return sheets

    except Exception as exc:
        logger.exception("[Parser] XLSX parse failed for %s: %s", filename, exc)
        return []


# ──────────────────────────────────────────────────────────────────────────────
# PPTX
# ──────────────────────────────────────────────────────────────────────────────

def _parse_pptx(raw: bytes, filename: str) -> list[dict[str, Any]]:
    try:
        from pptx import Presentation
    except ImportError:
        logger.error("[Parser] python-pptx not installed. Run: pip install python-pptx")
        return []

    try:
        presentation = Presentation(io.BytesIO(raw))
        slides: list[dict[str, Any]] = []

        for i, slide in enumerate(presentation.slides, start=1):
            texts: list[str] = []

            for shape in slide.shapes:
                if hasattr(shape, "has_text_frame") and shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        text = para.text.strip()
                        if text:
                            texts.append(text)

                if hasattr(shape, "has_table") and shape.has_table:
                    table = shape.table
                    for row in table.rows:
                        row_text = " | ".join(
                            cell.text.strip()
                            for cell in row.cells
                            if cell.text and cell.text.strip()
                        )
                        if row_text:
                            texts.append(row_text)

            normal_text = "\n".join(texts)

            if _should_ocr(normal_text):
                logger.info(
                    "[Parser] PPTX %s slide %s has short text; running OCR on images",
                    filename,
                    i,
                )
                ocr_text = _ocr_pptx_slide_images(slide, slide_num=i)
                normal_text = _append_ocr_text(normal_text, ocr_text)

            if normal_text.strip():
                slides.append(
                    {
                        "page": i,
                        "text": normal_text.strip(),
                    }
                )

        logger.info("[Parser] PPTX %s: extracted %s slides", filename, len(slides))
        return slides

    except Exception as exc:
        logger.exception("[Parser] PPTX parse failed for %s: %s", filename, exc)
        return []


def _ocr_pptx_slide_images(slide, slide_num: int) -> str:
    if not OCR_ENABLED:
        return ""

    try:
        from PIL import Image
        from rag.ocr import ocr_image

        texts: list[str] = []

        for idx, shape in enumerate(slide.shapes, start=1):
            try:
                if not hasattr(shape, "image"):
                    continue

                image_bytes = shape.image.blob
                image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
                text = ocr_image(image)

                if text:
                    texts.append(f"[OCR Slide {slide_num} Image {idx}]\n{text}")

            except Exception:
                continue

        return "\n\n".join(texts)

    except Exception as exc:
        logger.exception("[Parser] PPTX image OCR failed: %s", exc)
        return ""


# ──────────────────────────────────────────────────────────────────────────────
# TXT
# ──────────────────────────────────────────────────────────────────────────────

def _parse_txt(raw: bytes, filename: str) -> list[dict[str, Any]]:
    try:
        text = raw.decode("utf-8", errors="replace").strip()

        logger.info("[Parser] TXT %s: extracted %s chars", filename, len(text))
        return [{"page": 1, "text": text}] if text else []

    except Exception as exc:
        logger.exception("[Parser] TXT parse failed for %s: %s", filename, exc)
        return []