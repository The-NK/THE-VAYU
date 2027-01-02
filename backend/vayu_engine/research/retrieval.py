"""Public HTTPS source retrieval service with SSRF, redirect, size, bomb, HTML & PDF guards.

Security invariants:
- Validates URL scheme (HTTPS only) and public host before the initial request AND on
  every redirect hop (max 3 redirects).
- Enforces Content-Type allowlist, response byte cap, socket timeout, and decompression
  ratio / uncompressed size limits against archive bombs.
- Parses HTML safely via stdlib `HTMLParser` (no script execution), preserving heading
  and paragraph locators (`sec_N/p_M`).
- Extracts text from simple public PDFs (uncompressed and bounded FlateDecode streams)
  with per-page locators (`page_N`) and explicitly reports unreadable pages instead of
  fabricating missing content.
"""

from __future__ import annotations

import hashlib
import re
import urllib.error
import urllib.parse
import urllib.request
import zlib
from datetime import UTC, datetime
from html.parser import HTMLParser
from typing import Any

from vayu_engine.research.search import (
    ResearchSecurityError,
    detect_prompt_injection,
    sanitize_html_text,
    validate_research_url,
)

_CAPTCHA_MARKERS = ("g-recaptcha", "hcaptcha", "cf-challenge", "captcha-form", "please complete the captcha")
_PAYWALL_MARKERS = ("subscribe to continue reading", "this article is behind a paywall")


def access_gate_reason(text: str) -> str | None:
    visible = re.sub(r"<script[\s\S]*?</script>", " ", text, flags=re.IGNORECASE)
    visible = re.sub(r"<style[\s\S]*?</style>", " ", visible, flags=re.IGNORECASE)
    visible = re.sub(r"<[^>]+>", " ", visible)
    lowered = " ".join(visible.split()).lower()
    if len(lowered) > 1500:
        return None
    if any(marker in lowered for marker in _CAPTCHA_MARKERS):
        return "The source presented a CAPTCHA. The gate was not bypassed."
    if any(marker in lowered for marker in _PAYWALL_MARKERS):
        return "The source presented a paywall. The gate was not bypassed."
    return None


ALLOWED_CONTENT_TYPES = frozenset(
    {
        "text/html",
        "application/xhtml+xml",
        "text/plain",
        "application/json",
        "application/pdf",
    }
)
DEFAULT_MAX_BYTES = 2_000_000  # public pages such as Wikipedia exceed 512 KiB
DEFAULT_MAX_REDIRECTS = 3
MAX_DECOMPRESSED_BYTES = 2 * 1024 * 1024  # 2 MiB
MAX_DECOMPRESS_RATIO = 20.0
USER_AGENT = "VayuAssistant/0.4 (https://github.com/The-NK/THE-VAYU; public-source-retriever)"


class RetrievalError(ValueError):
    """Raised when a retrieved document exceeds safety/resource limits."""


def check_decompression_bounds(
    compressed_bytes: bytes,
    *,
    max_output_bytes: int = MAX_DECOMPRESSED_BYTES,
    max_ratio: float = MAX_DECOMPRESS_RATIO,
) -> bytes:
    """Safely decompress zlib/Flate data while rejecting decompression bombs."""
    if not compressed_bytes:
        return b""
    dobj = zlib.decompressobj()
    chunks: list[bytes] = []
    total = 0
    step = 16384
    data = compressed_bytes
    try:
        while data:
            out = dobj.decompress(data, max_length=step)
            total += len(out)
            if total > max_output_bytes:
                raise RetrievalError(
                    f"decompression_size_limit_exceeded:{total}>{max_output_bytes}"
                )
            if total > 4096 and total / max(1, len(compressed_bytes)) > max_ratio:
                raise RetrievalError(
                    f"decompression_ratio_limit_exceeded:{total / max(1, len(compressed_bytes)):.1f}x"
                )
            chunks.append(out)
            data = dobj.unconsumed_tail
        rem = dobj.flush(max_output_bytes + 1 - total)
        total += len(rem)
        if total > max_output_bytes:
            raise RetrievalError("decompression_size_limit_exceeded")
        if total > 4096 and total / max(1, len(compressed_bytes)) > max_ratio:
            raise RetrievalError("decompression_ratio_limit_exceeded")
        chunks.append(rem)
        return b"".join(chunks)
    except zlib.error as exc:
        raise RetrievalError(f"invalid_compressed_stream:{exc}") from exc


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, max_redirects: int = DEFAULT_MAX_REDIRECTS) -> None:
        super().__init__()
        self.max_redirects = max_redirects
        self.redirect_count = 0
        self.redirect_chain: list[str] = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.redirect_count += 1
        if self.redirect_count > self.max_redirects:
            raise ResearchSecurityError(f"Too many redirects (>{self.max_redirects}).")
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        validate_research_url(resolved, resolve_dns=True)
        self.redirect_chain.append(resolved)
        return super().redirect_request(req, fp, code, msg, headers, resolved)


class _StructuredHTMLParser(HTMLParser):
    """Extracts title, meta dates, section headings, paragraphs, and links without JS."""

    _SKIP_TAGS = frozenset({"script", "style", "noscript", "iframe", "object", "svg"})
    _HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4"})

    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self._skip_depth = 0
        self._in_title = False
        self._in_heading = False
        self._in_para = False
        self.title_parts: list[str] = []
        self.published_at: str | None = None
        self.modified_at: str | None = None
        self.sections: list[dict[str, Any]] = []
        self._cur_heading = ""
        self._cur_buf: list[str] = []
        self._sec_idx = 0
        self._p_idx = 0
        self.links: list[dict[str, str]] = []
        self._cur_href: str | None = None
        self._cur_link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if t in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if t == "meta":
            name = (attr_map.get("name") or attr_map.get("property") or "").lower()
            content = attr_map.get("content", "").strip()
            if content:
                if name in {"article:published_time", "pubdate", "date", "dc.date"} and not self.published_at:
                    self.published_at = content[:40]
                elif name in {"article:modified_time", "last-modified"} and not self.modified_at:
                    self.modified_at = content[:40]
        elif t == "title":
            self._in_title = True
        elif t in self._HEADING_TAGS:
            self._in_heading = True
            self._cur_buf = []
        elif t in {"p", "li", "dt"}:
            self._in_para = True
            self._cur_buf = []
        elif t == "a":
            href = attr_map.get("href", "").strip()
            if href and not href.lower().startswith(("javascript:", "data:", "vbscript:")):
                self._cur_href = urllib.parse.urljoin(self.base_url, href)
                self._cur_link_text = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self._SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth:
            return
        if t == "title":
            self._in_title = False
        elif t in self._HEADING_TAGS and self._in_heading:
            self._in_heading = False
            heading = sanitize_html_text(" ".join(self._cur_buf))
            if heading:
                self._sec_idx += 1
                self._p_idx = 0
                self._cur_heading = heading[:160]
                self.sections.append(
                    {"locator": f"sec_{self._sec_idx}", "heading": self._cur_heading, "text": ""}
                )
        elif t in {"p", "li", "dt"} and self._in_para:
            self._in_para = False
            para = sanitize_html_text(" ".join(self._cur_buf))
            if para and len(para) >= 12:
                self._p_idx += 1
                sec = self._sec_idx or 1
                self.sections.append(
                    {
                        "locator": f"sec_{sec}/p_{self._p_idx}",
                        "heading": self._cur_heading,
                        "text": para[:600],
                    }
                )
        elif t == "a" and self._cur_href:
            label = sanitize_html_text(" ".join(self._cur_link_text))[:100]
            if self._cur_href.startswith("https://") and len(self.links) < 25:
                self.links.append({"href": self._cur_href, "text": label})
            self._cur_href = None
            self._cur_link_text = []

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_title:
            self.title_parts.append(data)
        if self._in_heading or self._in_para:
            self._cur_buf.append(data)
        if self._cur_href:
            self._cur_link_text.append(data)


def parse_html_document(raw_html: str, base_url: str = "https://example.org") -> dict[str, Any]:
    parser = _StructuredHTMLParser(base_url)
    parser.feed(raw_html or "")
    parser.close()
    title = sanitize_html_text(" ".join(parser.title_parts)) or "Untitled page"
    text_blocks = [s["text"] for s in parser.sections if s["text"]]
    # Short lines are usually navigation. A citation needs a paragraph from the page.
    prose = [text for text in text_blocks if len(text) >= 80]
    main_text = " ".join(prose or text_blocks)[:4000]
    inj = detect_prompt_injection(f"{title} {main_text} {' '.join(text_blocks)}")
    return {
        "title": title,
        "published_at": parser.published_at,
        "modified_at": parser.modified_at,
        "sections": [s for s in parser.sections if s.get("text")][:2000],
        "main_text": main_text,
        "links": parser.links,
        "quarantined": bool(inj),
        "injection_flags": inj,
    }


_PDF_STREAM_RE = re.compile(rb"(<<.*?>>)\s*stream\r?\n", re.DOTALL)
_PDF_TEXT_LITERAL_RE = re.compile(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)")
_PDF_HEX_TJ_RE = re.compile(rb"<([0-9A-Fa-f]+)>\s*Tj")
_PDF_BFCHAR_RE = re.compile(rb"beginbfchar(.*?)endbfchar", re.DOTALL)
_PDF_BF_PAIR_RE = re.compile(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>")
_PDF_PAGE_RE = re.compile(rb"/Type\s*/Page(?!s)")


def _decode_pdf_literal(raw: bytes) -> str:
    unescaped = (
        raw.replace(rb"\(", b"(")
        .replace(rb"\)", b")")
        .replace(rb"\\\\", b"\\")
        .replace(rb"\n", b"\n")
        .replace(rb"\r", b" ")
    )
    return unescaped.decode("latin-1", errors="replace")


def _pdf_stream_bytes(raw_bytes: bytes, dictionary: bytes, start: int) -> bytes:
    length = re.search(rb"/Length\s+(\d+)(?!\s+\d+\s+R)", dictionary)
    if length:
        size = int(length.group(1))
        return raw_bytes[start : start + size]
    end = raw_bytes.find(b"endstream", start)
    if end < 0:
        return b""
    return raw_bytes[start:end].rstrip(b"\r\n")


def _pdf_tounicode_map(decoded: bytes) -> dict[int, str]:
    mapping: dict[int, str] = {}
    for block in _PDF_BFCHAR_RE.findall(decoded):
        for src, dst in _PDF_BF_PAIR_RE.findall(block):
            try:
                mapping[int(src, 16)] = bytes.fromhex(dst.decode("ascii")).decode("utf-16-be")
            except (ValueError, UnicodeDecodeError):
                continue
    return mapping


def _decode_pdf_hex_width(raw: bytes, mapping: dict[int, str], width: int) -> str | None:
    if len(raw) % width:
        return None
    chars: list[str] = []
    for index in range(0, len(raw), width):
        code = int(raw[index : index + width], 16)
        letter = mapping.get(code)
        if letter is None:
            return None
        chars.append(letter)
    return "".join(chars)


def _decode_pdf_hex(raw: bytes, mapping: dict[int, str]) -> str | None:
    if len(raw) % 2:
        return None
    if mapping and max(mapping) <= 255:
        single = _decode_pdf_hex_width(raw, mapping, 2)
        if single is not None:
            return single
    if len(raw) % 4 == 0:
        return _decode_pdf_hex_width(raw, mapping, 4)
    return None


def _iter_pdf_streams(raw_bytes: bytes) -> list[tuple[bytes, bytes]]:
    found: list[tuple[bytes, bytes]] = []
    for match in re.finditer(rb"stream\r?\n", raw_bytes):
        prefix = raw_bytes[max(0, match.start() - 800) : match.start()]
        if not prefix.rstrip().endswith(b">>"):
            continue
        start = prefix.rfind(b"<<")
        if start < 0:
            continue
        dictionary = prefix[start:]
        if b"/Length" not in dictionary or b"endstream" in dictionary:
            continue
        payload = _pdf_stream_bytes(raw_bytes, dictionary, match.end())
        found.append((dictionary, payload))
    return found


def _readable_pdf_text(text: str) -> bool:
    return bool(text) and any(ch.isalnum() for ch in text) and all(ch.isprintable() or ch.isspace() for ch in text)


def extract_pdf_pages(raw_bytes: bytes, *, max_bytes: int = MAX_DECOMPRESSED_BYTES) -> dict[str, Any]:
    """Extract text from PDF content streams with `page_N` locators and honest unreadable flags."""
    if not raw_bytes or not raw_bytes.startswith(b"%PDF-"):
        raise RetrievalError("invalid_pdf_header")
    if len(raw_bytes) > max_bytes:
        raise RetrievalError("pdf_size_limit_exceeded")

    pages: list[dict[str, Any]] = []
    unreadable_pages: list[int] = []
    streams = _iter_pdf_streams(raw_bytes)
    if not streams:
        return {
            "page_count": 0,
            "pages": [],
            "unreadable_pages": [1],
            "note": "No readable text streams found in PDF.",
        }

    decoded_streams: list[tuple[bytes, bytes]] = []
    mapping: dict[int, str] = {}
    for dictionary, payload in streams:
        decoded = payload
        if b"/FlateDecode" in dictionary:
            try:
                decoded = check_decompression_bounds(payload)
            except RetrievalError:
                decoded_streams.append((dictionary, b""))
                continue
        decoded_streams.append((dictionary, decoded))
        if b"begincmap" in decoded:
            mapping.update(_pdf_tounicode_map(decoded))

    content_index = 0
    for dictionary, decoded in decoded_streams:
        if (
            b"/Length1" in dictionary
            or b"/FontFile" in dictionary
            or b"begincmap" in decoded
            or (b"Tj" not in decoded and b"TJ" not in decoded)
        ):
            continue
        content_index += 1
        if b"/Subtype /Image" in dictionary or b"/Subtype/Image" in dictionary or not decoded:
            unreadable_pages.append(content_index)
            continue
        pieces: list[tuple[int, str]] = []
        hex_failed = False
        for item in _PDF_TEXT_LITERAL_RE.finditer(decoded):
            pieces.append((item.start(), _decode_pdf_literal(item.group(1))))
        for item in _PDF_HEX_TJ_RE.finditer(decoded):
            decoded_hex = _decode_pdf_hex(item.group(1), mapping)
            if decoded_hex is None:
                hex_failed = True
                break
            pieces.append((item.start(), decoded_hex))
        pieces.sort(key=lambda item: item[0])
        text = re.sub(r"\s+", " ", "".join(part for _, part in pieces)).strip()
        if hex_failed or not _readable_pdf_text(text):
            unreadable_pages.append(content_index)
            continue
        pages.append({"locator": f"page_{content_index}", "page": content_index, "text": text[:2000]})

    page_objects = len(_PDF_PAGE_RE.findall(raw_bytes))
    return {
        "page_count": page_objects or content_index,
        "pages": pages,
        "unreadable_pages": unreadable_pages,
        "note": (
            f"Unreadable or image-only page(s): {unreadable_pages}"
            if unreadable_pages
            else "All detected PDF text streams extracted."
        ),
    }


class PublicSourceRetriever:
    """Bounded, SSRF-safe public HTTPS document retriever."""

    def __init__(
        self,
        *,
        max_bytes: int = DEFAULT_MAX_BYTES,
        timeout_seconds: float = 8.0,
        max_redirects: int = DEFAULT_MAX_REDIRECTS,
    ) -> None:
        self.max_bytes = max_bytes
        self.timeout_seconds = timeout_seconds
        self.max_redirects = max_redirects

    def fetch(self, raw_url: str, *, max_bytes_override: int | None = None) -> dict[str, Any]:
        """Fetch and safely parse an HTTPS public URL with strict SSRF and size guards."""
        target = validate_research_url(raw_url, resolve_dns=True)
        cap = max_bytes_override if max_bytes_override is not None else self.max_bytes
        retrieved_at = datetime.now(UTC).isoformat()
        redir_handler = _SafeRedirectHandler(max_redirects=self.max_redirects)
        opener = urllib.request.build_opener(redir_handler)
        req = urllib.request.Request(
            target,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,text/plain,application/json,application/pdf;q=0.9,*/*;q=0.1",
            },
        )
        try:
            with opener.open(req, timeout=self.timeout_seconds) as resp:
                final_url = validate_research_url(resp.geturl() or target, resolve_dns=True)
                raw_ct = (resp.headers.get("Content-Type") or "text/plain").split(";")[0].strip().lower()
                if raw_ct not in ALLOWED_CONTENT_TYPES:
                    return {
                        "url": target,
                        "final_url": final_url,
                        "retrieval_status": "blocked",
                        "content_type": raw_ct,
                        "error": f"Unsupported content type '{raw_ct}'.",
                        "retrieved_at": retrieved_at,
                    }
                content_len = resp.headers.get("Content-Length")
                if content_len and content_len.isdigit() and int(content_len) > cap:
                    return {
                        "url": target,
                        "final_url": final_url,
                        "retrieval_status": "oversized",
                        "content_type": raw_ct,
                        "bytes_read": 0,
                        "error": f"Document exceeds safe limit ({cap} bytes).",
                        "retrieved_at": retrieved_at,
                    }
                raw = resp.read(cap + 1)
                if len(raw) > cap:
                    return {
                        "url": target,
                        "final_url": final_url,
                        "retrieval_status": "oversized",
                        "content_type": raw_ct,
                        "bytes_read": len(raw),
                        "error": f"Response stream exceeded safe limit ({cap} bytes).",
                        "retrieved_at": retrieved_at,
                    }
                encoding = (resp.headers.get("Content-Encoding") or "").lower()
                if encoding in {"gzip", "deflate"}:
                    if encoding == "gzip":
                        dobj = zlib.decompressobj(16 + zlib.MAX_WBITS)
                        out = dobj.decompress(raw, max_length=MAX_DECOMPRESSED_BYTES + 1)
                        if len(out) > MAX_DECOMPRESSED_BYTES:
                            raise RetrievalError("decompression_size_limit_exceeded")
                        if len(out) > 4096 and len(out) / max(1, len(raw)) > MAX_DECOMPRESS_RATIO:
                            raise RetrievalError("decompression_ratio_limit_exceeded")
                        raw = out
                    else:
                        raw = check_decompression_bounds(raw)
        except ResearchSecurityError:
            raise
        except urllib.error.HTTPError as exc:
            return {
                "url": target,
                "retrieval_status": "blocked" if exc.code in (401, 403, 451) else "inaccessible",
                "http_status": exc.code,
                "error": f"Upstream returned HTTP {exc.code}.",
                "retrieved_at": retrieved_at,
            }
        except (urllib.error.URLError, TimeoutError, OSError, RetrievalError) as exc:
            return {
                "url": target,
                "retrieval_status": "inaccessible",
                "error": f"Retrieval failed safely ({type(exc).__name__}: {exc}).",
                "retrieved_at": retrieved_at,
            }

        sha = hashlib.sha256(raw).hexdigest()
        domain = (urllib.parse.urlparse(final_url).hostname or "").lower()
        base: dict[str, Any] = {
            "source_id": f"src_{sha[:12]}",
            "url": target,
            "final_url": final_url,
            "domain": domain,
            "retrieval_status": "retrieved",
            "content_type": raw_ct,
            "size_bytes": len(raw),
            "sha256": sha,
            "redirect_chain": redir_handler.redirect_chain,
            "retrieved_at": retrieved_at,
        }
        if raw_ct == "application/pdf":
            pdf = extract_pdf_pages(raw, max_bytes=cap)
            base.update(
                {
                    "title": domain,
                    "pages": pdf["pages"],
                    "page_count": pdf["page_count"],
                    "unreadable_pages": pdf["unreadable_pages"],
                    "main_text": " ".join(p["text"] for p in pdf["pages"])[:4000],
                    "note": pdf["note"],
                }
            )
            return base
        text = raw.decode("utf-8", errors="replace")
        gate = access_gate_reason(text)
        if gate:
            return {
                "url": target,
                "final_url": final_url,
                "retrieval_status": "blocked",
                "content_type": raw_ct,
                "error": gate,
                "retrieved_at": retrieved_at,
            }
        if raw_ct in {"text/html", "application/xhtml+xml"}:
            parsed = parse_html_document(text, base_url=final_url)
            base.update(parsed)
        else:
            clean = sanitize_html_text(text)[:4000]
            inj = detect_prompt_injection(clean)
            base.update(
                {
                    "title": domain,
                    "main_text": clean,
                    "sections": [{"locator": "sec_1/p_1", "heading": "", "text": clean[:600]}],
                    "links": [],
                    "quarantined": bool(inj),
                    "injection_flags": inj,
                }
            )
        return base
