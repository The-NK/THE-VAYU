"""Local attachment parsing. Content stays on this machine and is never sent to a model."""

from __future__ import annotations

import base64
import hashlib
import struct
from pathlib import PurePosixPath
from typing import Any

from vayu_engine.research.retrieval import (
    MAX_DECOMPRESS_RATIO,
    MAX_DECOMPRESSED_BYTES,
    RetrievalError,
    extract_pdf_pages,
)
from vayu_engine.tools.documents import analyze_document

MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
MAX_IMAGE_DIMENSION = 4096
TEXT_TYPES = {
    "text/plain": ".txt",
    "text/csv": ".csv",
    "text/markdown": ".md",
    "application/json": ".json",
}
IMAGE_PREFIX = "image/"
AUDIO_TYPES = frozenset({"audio/wav", "audio/wave", "audio/x-wav"})


class AttachmentError(ValueError):
    """Raised when an attachment cannot be accepted or parsed safely."""

    def __init__(self, code: str, status_code: int = 422) -> None:
        super().__init__(code)
        self.code = code
        self.status_code = status_code


def safe_filename(filename: str) -> str:
    raw = filename.strip()
    if not raw or "/" in raw or "\\" in raw or ".." in raw:
        raise AttachmentError("unsafe_filename")
    name = PurePosixPath(raw).name.strip()
    if not name or name in {".", ".."}:
        raise AttachmentError("unsafe_filename")
    return name[:120]


def decode_attachment(content_base64: str) -> bytes:
    try:
        raw = base64.b64decode(content_base64, validate=True)
    except Exception as exc:
        raise AttachmentError("invalid_attachment_encoding") from exc
    if len(raw) > MAX_ATTACHMENT_BYTES:
        raise AttachmentError("attachment_too_large", 413)
    return raw


def parse_attachment(
    *,
    filename: str,
    content_type: str,
    raw: bytes,
    consent: bool,
    speech_languages: list[str],
    transcribe,
) -> dict[str, Any]:
    kind = content_type.lower().split(";", 1)[0].strip()
    digest = hashlib.sha256(raw).hexdigest()
    base = {
        "filename": filename,
        "content_type": kind,
        "size_bytes": len(raw),
        "sha256": digest,
        "processing_destination": "local_parser",
        "provider_sent": False,
        "visual_inference": "not_run",
        "model_inferred_details": None,
    }
    if kind.startswith("video/"):
        return {
            **base,
            "supported": False,
            "modality": "video",
            "extracted_text": "",
            "pages": [],
            "limitation": "Frame analysis is not implemented for video attachments.",
            "next_step": "Attach a still image or a text transcript instead of requesting video frames.",
            "missing_content": "Video frames were not analyzed.",
            "read_note": "No video provider was called.",
        }
    if kind.startswith(IMAGE_PREFIX):
        dimensions = _image_dimensions(raw)
        if dimensions is None:
            raise AttachmentError("image_decode_failed", 422)
        if dimensions[0] > MAX_IMAGE_DIMENSION or dimensions[1] > MAX_IMAGE_DIMENSION:
            raise AttachmentError("image_dimension_limit_exceeded", 413)
        return {
            **base,
            "supported": True,
            "modality": "image",
            "extracted_text": "",
            "pages": [],
            "missing_content": "Image bytes were stored locally. No visual description was generated.",
            "read_note": "No page or image context was inferred.",
        }
    if kind in AUDIO_TYPES:
        if not consent:
            raise AttachmentError("audio_consent_required", 403)
        if not speech_languages:
            return {
                **base,
                "supported": True,
                "modality": "audio",
                "extracted_text": "",
                "transcript": "",
                "transcript_status": "unavailable",
                "read_note": "No local speech language is installed, so no transcript was produced.",
            }
        try:
            text = transcribe(speech_languages[0], raw)
        except Exception as exc:
            raise AttachmentError("invalid_audio_format") from exc
        return {
            **base,
            "supported": True,
            "modality": "audio",
            "extracted_text": text,
            "transcript": text,
            "transcript_status": "local",
            "read_note": "The transcript came from the local speech recognizer.",
        }
    if kind in {"application/zip", "application/x-zip-compressed"} or filename.lower().endswith(".zip"):
        _reject_zip_bomb(raw)
        raise AttachmentError("unsupported_content_type")
    if kind == "application/pdf":
        if not raw.startswith(b"%PDF"):
            raise AttachmentError("content_type_mismatch")
        try:
            extracted = extract_pdf_pages(raw)
        except RetrievalError as exc:
            raise AttachmentError(str(exc) or "invalid_pdf") from exc
        pages = extracted.get("pages") or []
        text = " ".join(str(page.get("text") or "") for page in pages).strip()
        missing = extracted.get("unreadable_pages") or []
        return {
            **base,
            "supported": True,
            "modality": "document",
            "extracted_text": text,
            "pages": pages,
            "unreadable_pages": missing,
            "missing_content": (
                f"Unreadable or image-only page(s): {missing}" if missing else None
            ),
            "read_note": extracted.get("note") or "PDF text extraction finished.",
            "source_kind": "extracted_document_text",
        }
    extension = TEXT_TYPES.get(kind)
    if extension is None:
        raise AttachmentError("unsupported_content_type")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AttachmentError("attachment_not_utf8") from exc
    if len(text) > 12000:
        text = text[:12000]
        truncated = True
    else:
        truncated = False
    analyzed = analyze_document(filename if filename.lower().endswith(extension) else f"file{extension}", text)
    return {
        **base,
        "supported": True,
        "modality": "document",
        "extracted_text": text,
        "preview": analyzed.get("preview"),
        "incomplete_read": bool(analyzed.get("incomplete_read") or truncated),
        "read_note": analyzed.get("read_note"),
        "source_kind": "extracted_document_text",
        "untrusted": True,
    }


def _image_dimensions(raw: bytes) -> tuple[int, int] | None:
    if raw.startswith(b"\x89PNG\r\n\x1a\n") and len(raw) >= 24 and raw[12:16] == b"IHDR":
        width, height = struct.unpack(">II", raw[16:24])
        return int(width), int(height)
    if raw.startswith(b"\xff\xd8"):
        index = 2
        while index + 9 < len(raw):
            if raw[index] != 0xFF:
                return None
            marker = raw[index + 1]
            if marker in {0xC0, 0xC1, 0xC2}:
                height, width = struct.unpack(">HH", raw[index + 5 : index + 9])
                return int(width), int(height)
            if index + 3 >= len(raw):
                return None
            length = struct.unpack(">H", raw[index + 2 : index + 4])[0]
            index += 2 + length
    return None


def _reject_zip_bomb(raw: bytes) -> None:
    import io
    import zipfile

    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            total = 0
            for info in archive.infolist():
                total += int(info.file_size)
                if info.file_size > 4096 and info.file_size / max(1, info.compress_size) > MAX_DECOMPRESS_RATIO:
                    raise AttachmentError("decompression_ratio_limit_exceeded", 422)
                if total > MAX_DECOMPRESSED_BYTES:
                    raise AttachmentError("decompression_size_limit_exceeded", 422)
    except AttachmentError:
        raise
    except zipfile.BadZipFile as exc:
        raise AttachmentError("invalid_zip") from exc


def summarize_attachment(item: dict[str, Any]) -> dict[str, Any]:
    """Summarize parsed attachment text and name every unreadable page."""
    missing = [int(page) for page in (item.get("unreadable_pages") or [])]
    text = str(item.get("extracted_text") or "").strip()
    if item.get("modality") == "video":
        return {
            "attachment_id": item.get("attachment_id"),
            "filename": item.get("filename"),
            "summary": item.get("limitation") or "Frame analysis is not implemented for video attachments.",
            "extracted_text": "",
            "unreadable_pages": [],
            "missing_content": item.get("missing_content"),
            "limitation": item.get("limitation"),
            "next_step": item.get("next_step"),
            "fabricated_page_summary": False,
            "provider_sent": False,
            "complete": False,
        }
    if missing and not text:
        summary = (
            "No readable page text was extracted. "
            f"Unreadable or image-only page(s): {missing}. "
            "No page summary was invented."
        )
    elif missing:
        summary = f"{text}\nMissing content: unreadable or image-only page(s) {missing}."
    elif text:
        summary = text
    else:
        summary = "The document contained no extractable text. No page summary was invented."
    return {
        "attachment_id": item.get("attachment_id"),
        "filename": item.get("filename"),
        "summary": summary,
        "extracted_text": text,
        "unreadable_pages": missing,
        "missing_content": item.get("missing_content"),
        "fabricated_page_summary": False,
        "provider_sent": False,
        "complete": not missing and bool(text),
    }
