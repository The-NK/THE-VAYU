"""Document analysis and SHA-256 verified sandbox artifact generation."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any

from vayu_engine.research.search import detect_prompt_injection
from vayu_engine.sandbox.executor import SandboxExecutor

SUPPORTED_ANALYZE_EXTS = frozenset({".txt", ".md", ".csv", ".json", ".py", ".ts", ".js"})
SUPPORTED_ARTIFACT_FORMATS = frozenset({"md", "txt", "json", "csv"})


def analyze_document(filename: str, content: str) -> dict[str, Any]:
    """Analyze supported text/structured documents with prompt-injection screening."""
    ext = Path(filename.strip()).suffix.lower()
    if ext not in SUPPORTED_ANALYZE_EXTS:
        raise ValueError(
            f"Unsupported document type '{ext or 'unknown'}'. Supported: {', '.join(sorted(SUPPORTED_ANALYZE_EXTS))}."
        )
    text = content or ""
    lines = text.splitlines()
    words = text.split()
    injection_hits = detect_prompt_injection(text)
    meta: dict[str, Any] = {
        "filename": Path(filename).name,
        "extension": ext,
        "bytes": len(text.encode("utf-8")),
        "lines": len(lines),
        "words": len(words),
        "prompt_injection_detected": bool(injection_hits),
        "injection_flags": injection_hits,
        "untrusted": True,
        "treated_as_instructions": False,
    }
    if ext == ".md":
        meta["headings"] = [ln.strip() for ln in lines if ln.lstrip().startswith("#")][:20]
    elif ext == ".json":
        parsed = json.loads(text)
        meta["json_type"] = type(parsed).__name__
        if isinstance(parsed, dict):
            meta["top_level_keys"] = sorted(parsed.keys())[:30]
        elif isinstance(parsed, list):
            meta["item_count"] = len(parsed)
    elif ext == ".csv":
        rows = list(csv.reader(io.StringIO(text)))
        meta["row_count"] = len(rows)
        meta["headers"] = rows[0][:20] if rows else []
    meta["sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    meta["preview"] = text[:240]
    meta["preview_truncated"] = len(text) > 240
    incomplete = len(text) == 0 or len(text) >= 12000
    meta["incomplete_read"] = incomplete
    if len(text) == 0:
        meta["read_note"] = "The document was empty, so no content was extracted."
    elif len(text) >= 12000:
        meta["read_note"] = "The submitted text reached the analysis limit, so the read may be incomplete."
    else:
        meta["read_note"] = "The submitted text was read in full."
    return meta


def generate_artifact(
    sandbox: SandboxExecutor,
    *,
    relative_path: str,
    title: str,
    content: str,
    fmt: str = "md",
    overwrite: bool = False,
) -> dict[str, Any]:
    """Generate a sandbox artifact and verify its integrity by SHA-256 read-back."""
    clean_fmt = fmt.strip().lower().lstrip(".")
    if clean_fmt not in SUPPORTED_ARTIFACT_FORMATS:
        raise ValueError(
            f"Unsupported artifact format '{clean_fmt}'. Supported: {', '.join(sorted(SUPPORTED_ARTIFACT_FORMATS))}."
        )
    clean_rel = relative_path.strip()
    if not clean_rel:
        raise ValueError("artifact_path_required")
    if not clean_rel.lower().endswith(f".{clean_fmt}"):
        clean_rel = f"{clean_rel}.{clean_fmt}"
    requested = clean_rel
    target = sandbox.resolve_safe_path(clean_rel)
    separated = False
    if target.exists() and not overwrite:
        stem = Path(clean_rel)
        candidate = f"{stem.with_suffix('').as_posix()}.generated{stem.suffix}"
        if sandbox.resolve_safe_path(candidate).exists():
            raise ValueError("overwrite_requires_approval")
        clean_rel = candidate
        separated = True

    body = content
    if clean_fmt == "md" and title and not body.lstrip().startswith("#"):
        body = f"# {title.strip()}\n\n{body}"
    elif clean_fmt == "json":
        # Validate JSON structure before saving
        parsed = json.loads(body) if body.strip() else {"title": title}
        body = json.dumps(parsed, indent=2, sort_keys=True)

    expected_bytes = body.encode("utf-8")
    expected_sha = hashlib.sha256(expected_bytes).hexdigest()

    sandbox.write_file(clean_rel, body)
    read_back = sandbox.resolve_safe_path(clean_rel).read_bytes()
    actual_sha = hashlib.sha256(read_back).hexdigest()
    verified = actual_sha == expected_sha
    if not verified:
        raise RuntimeError("artifact_readback_mismatch")

    return {
        "path": clean_rel,
        "requested_path": requested,
        "separated_from_original": separated,
        "overwritten": bool(overwrite and not separated),
        "format": clean_fmt,
        "title": title,
        "size_bytes": len(read_back),
        "sha256": actual_sha,
        "verified": True,
    }
