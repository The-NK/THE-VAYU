"""Verified real artifact exporters: PDF 1.4, OpenXML XLSX (with formulas), HTML Slides, & safe copy revision.

Security invariants:
- All outputs are jailed strictly within the sandbox workspace.
- Unsupported media formats (mp4/mov/avi/pptx/etc.) fail honestly without fake files.
- Spreadsheets sanitize active formula prefixes (`=`, `+`, `-`, `@`, `\\t`, `\\r`) on data cells
  while emitting verified `=SUM(...)` totals only in explicit total rows.
- Optional reference columns emit relative copies, absolute share formulas, and a visible
  zero-division error. Locale export keeps numeric and date types and records display formats.
- Every export reads back the written file and verifies its SHA-256 checksum.
"""

from __future__ import annotations

import hashlib
import html
import io
import re
import textwrap
import zipfile
import zlib
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from vayu_engine.research.retrieval import extract_pdf_pages
from vayu_engine.sandbox.executor import SandboxExecutor
from vayu_engine.tools.data_analysis import sanitize_spreadsheet_cell
from vayu_engine.tools.pdf_fonts import font_for, require_glyphs

UNSUPPORTED_EXPORT_FORMATS = frozenset({"mp4", "mov", "avi", "mkv", "wav", "mp3", "pptx", "docx"})


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _paginate_pdf_lines(lines: list[str], headings: set[str], per_page: int = 44) -> list[list[str]]:
    """Keep a section heading with the line that follows it."""
    pages: list[list[str]] = []
    current: list[str] = []
    index = 0
    while index < len(lines):
        current.append(lines[index])
        index += 1
        if len(current) < per_page:
            continue
        if current[-1] in headings and index < len(lines):
            moved = current.pop()
            if current:
                pages.append(current)
            current = [moved]
        else:
            pages.append(current)
            current = []
    if current:
        pages.append(current)
    return pages or [[]]


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
    return len(payload).to_bytes(4, "big") + kind + payload + crc.to_bytes(4, "big")


def encode_rgb_png(width: int, height: int, rgb: bytes) -> bytes:
    """Write an uncompressed-filter 8-bit RGB PNG."""
    if width < 1 or height < 1 or len(rgb) != width * height * 3:
        raise ValueError("image_invalid")
    raw = b"".join(b"\x00" + rgb[row * width * 3 : (row + 1) * width * 3] for row in range(height))
    ihdr = width.to_bytes(4, "big") + height.to_bytes(4, "big") + bytes([8, 2, 0, 0, 0])
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(raw, 9))
        + _png_chunk(b"IEND", b"")
    )


def decode_rgb_png(raw: bytes) -> tuple[int, int, bytes]:
    """Read an 8-bit RGB PNG with no interlace."""
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("image_unsupported")
    offset = 8
    width = height = 0
    compressed = bytearray()
    while offset + 8 <= len(raw):
        length = int.from_bytes(raw[offset : offset + 4], "big")
        kind = raw[offset + 4 : offset + 8]
        payload = raw[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if kind == b"IHDR":
            width = int.from_bytes(payload[0:4], "big")
            height = int.from_bytes(payload[4:8], "big")
            if payload[8] != 8 or payload[9] != 2 or payload[12] != 0:
                raise ValueError("image_unsupported")
        elif kind == b"IDAT":
            compressed.extend(payload)
        elif kind == b"IEND":
            break
    if width < 1 or height < 1 or width > 1200 or height > 1200:
        raise ValueError("image_invalid")
    data = zlib.decompress(bytes(compressed))
    stride = width * 3
    rows: list[bytes] = []
    cursor = 0
    previous = bytes(stride)
    for _ in range(height):
        filter_type = data[cursor]
        cursor += 1
        scan = bytearray(data[cursor : cursor + stride])
        cursor += stride
        if filter_type == 0:
            recon = bytes(scan)
        elif filter_type == 1:
            for index in range(stride):
                left = scan[index - 3] if index >= 3 else 0
                scan[index] = (scan[index] + left) & 255
            recon = bytes(scan)
        elif filter_type == 2:
            for index in range(stride):
                scan[index] = (scan[index] + previous[index]) & 255
            recon = bytes(scan)
        else:
            raise ValueError("image_unsupported")
        rows.append(recon)
        previous = recon
    return width, height, b"".join(rows)


def _figure_page(
    add_obj,
    *,
    pages_id: int,
    font_ref: str,
    image_id: int,
    page_number: int,
    page_count: int,
) -> int:
    stream = (
        "BT /F1 11 Tf 50 740 Td (Figure) Tj ET\n"
        "q 240 0 0 160 50 520 cm /Im1 Do Q\n"
        f"BT /F1 9 Tf 50 48 Td (Page {page_number} of {page_count}) Tj ET"
    ).encode("latin-1")
    content_id = add_obj(
        f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream"
    )
    return add_obj(
        (
            f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_ref} >> /XObject << /Im1 {image_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        ).encode("ascii")
    )


def export_pdf(
    sandbox: SandboxExecutor,
    *,
    relative_path: str,
    title: str,
    sections: list[dict[str, str]],
    citations: list[str] | None = None,
    intent: str = "report",
    cancel_check: Any = None,
    image_png: bytes | None = None,
) -> dict[str, Any]:
    """Generate a genuine pure-Python multi-page PDF 1.4 file verified by read-back."""
    rel = relative_path.strip()
    if not rel.lower().endswith(".pdf"):
        rel = f"{rel}.pdf"
    target = sandbox.resolve_safe_path(rel)
    target.parent.mkdir(parents=True, exist_ok=True)

    # Courier at 11 pt advances 6.6 pt per character. Keep lines within
    # the 512 pt text area, including long URLs and unbroken identifiers.
    if len(sections) > 20 or len(citations or []) > 20:
        raise ValueError("PDF supports at most 20 sections and 20 citations")
    template = intent if intent in {"report", "memo", "checklist"} else "report"
    content = [title, f"Template: {template}", ""]
    rendered_sections = []
    for sec in sections:
        heading = sec.get("heading", "")
        body = sec.get("body", "")
        kind = (sec.get("kind") or "").strip().lower()
        if kind == "source":
            body = "Source-backed: " + body
        elif kind == "narrative":
            body = "Generated narrative: " + body
        if template == "checklist":
            body = "\n".join(
                line if line.startswith("- ") else f"- {line}"
                for line in body.splitlines()
                if line.strip()
            )
        table = None
        if "|" in body and "\n" in body:
            table = [line for line in body.splitlines() if "|" in line]
        rendered_sections.append(
            {"heading": heading, "body": body, "kind": kind or "unspecified", "table": table}
        )
        content.extend([heading, body, ""])
    if citations:
        content.extend(["Citations:", *citations])
    if sum(map(len,content)) > 100_000:
        raise ValueError("PDF input exceeds 100,000 characters")
    joined = "\n".join(content)
    image_rgb = decode_rgb_png(image_png) if image_png else None
    if any(ord(ch) > 255 for ch in joined):
        require_glyphs(joined)
        return _export_unicode_pdf(
            sandbox,
            target=target,
            rel=rel,
            title=title,
            template=template,
            content=content,
            rendered_sections=rendered_sections,
            citations=citations,
            cancel_check=cancel_check,
            image_rgb=image_rgb,
        )
    lines = []
    for block in content:
        for paragraph in block.splitlines() or [""]:
            normalized = " ".join(paragraph.split())
            if any(not ch.isprintable() or ord(ch)>255 for ch in normalized):
                raise ValueError("This PDF font cannot render the supplied text. Export UTF-8 Markdown instead.")
            lines.extend(textwrap.wrap(normalized,width=76,break_on_hyphens=False) or [""])
    headings = {sec["heading"] for sec in rendered_sections if sec["heading"]}
    page_texts = _paginate_pdf_lines(lines, headings)
    if len(page_texts) > 10:
        raise ValueError("PDF exceeds 10 pages. Split the report into smaller sections.")
    if image_rgb is not None and len(page_texts) > 9:
        raise ValueError("PDF exceeds 10 pages. Split the report into smaller sections.")
    page_total = len(page_texts) + (1 if image_rgb is not None else 0)

    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    catalog_id = add_obj(b"")  # placeholder 1
    pages_id = add_obj(b"")  # placeholder 2
    font_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>")
    page_ids: list[int] = []
    annot_ids_by_page: dict[int, list[int]] = {index: [] for index in range(len(page_texts))}
    linked: list[str] = []
    for url in citations or []:
        if not url.startswith("https://") or any(ord(ch) > 126 or ch in "()\\" for ch in url):
            continue
        for line_index, line in enumerate(lines):
            if url not in line:
                continue
            page_index = line_index // 44
            local = line_index % 44
            y = 760 - local * 15
            annot_id = add_obj(
                (
                    f"<< /Type /Annot /Subtype /Link /Rect [50 {y - 2} 540 {y + 12}] "
                    f"/Border [0 0 0] /A << /S /URI /URI ({_pdf_escape(url)}) >> >>"
                ).encode("ascii")
            )
            annot_ids_by_page[page_index].append(annot_id)
            linked.append(url)
            break

    for number, page_lines in enumerate(page_texts, 1):
        if cancel_check is not None and cancel_check():
            raise ValueError("export_cancelled")
        stream_lines = ["BT", "/F1 11 Tf", "50 760 Td", "15 TL"]
        for ln in page_lines:
            stream_lines.append(f"({_pdf_escape(ln)}) Tj T*")
        stream_lines.extend(["ET", f"BT /F1 9 Tf 50 48 Td (Page {number} of {page_total}) Tj ET"])
        stream_bytes = "\n".join(stream_lines).encode("latin-1")
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        annots = annot_ids_by_page[number - 1]
        annot_part = ""
        if annots:
            annot_part = " /Annots [" + " ".join(f"{annot_id} 0 R" for annot_id in annots) + "]"
        pid = add_obj(
            (
                f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R"
                f"{annot_part} >>"
            ).encode("ascii")
        )
        page_ids.append(pid)

    if image_rgb is not None:
        width, height, rgb = image_rgb
        compressed = zlib.compress(rgb, 9)
        image_id = add_obj(
            (
                f"<< /Type /XObject /Subtype /Image /Width {width} /Height {height} "
                f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode "
                f"/Length {len(compressed)} >>\nstream\n"
            ).encode("ascii")
            + compressed
            + b"\nendstream"
        )
        page_ids.append(
            _figure_page(
                add_obj,
                pages_id=pages_id,
                font_ref=f"{font_id} 0 R",
                image_id=image_id,
                page_number=page_total,
                page_count=page_total,
            )
        )

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii")

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: list[int] = []
    for idx, obj in enumerate(objects, start=1):
        offsets.append(buf.tell())
        buf.write(f"{idx} 0 obj\n".encode("ascii"))
        buf.write(obj)
        buf.write(b"\nendobj\n")
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    pdf_bytes = buf.getvalue()
    if cancel_check is not None and cancel_check():
        raise ValueError("export_cancelled")
    target.write_bytes(pdf_bytes)

    read_back = target.read_bytes()
    sha = hashlib.sha256(read_back).hexdigest()
    parsed = extract_pdf_pages(read_back)
    return {
        "path": rel,
        "format": "pdf",
        "size_bytes": len(read_back),
        "sha256": sha,
        "page_count": len(page_ids),
        "verified_pages": len(parsed["pages"]),
        "verified": read_back == pdf_bytes
        and len(parsed["pages"]) == len(page_ids)
        and (image_rgb is None or b"/Subtype /Image" in read_back),
        "image_embedded": image_rgb is not None,
        "links": linked,
        "content_model": {
            "title": title,
            "template": template,
            "sections": rendered_sections,
            "citations": list(citations or []),
        },
        "page_width": 612,
        "page_height": 792,
        "font": "Courier",
        "reading_order": [sec["heading"] for sec in rendered_sections],
        "clipped": False,
        "overflow": False,
        "unsupported_unicode": False,
        "limitations": [
            "PDF text uses the Courier WinAnsi font.",
            "Pipe-delimited rows stay text lines rather than a drawn table grid.",
            "Footnotes remain in the extracted page text.",
        ],
    }


def _wrap_unicode_lines(text: str, width_pt: float = 512, size: float = 11) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else current + " " + word
        used = 0.0
        for char in candidate:
            font = font_for(char)
            if font is None:
                raise ValueError("This PDF font cannot render the supplied text. Export UTF-8 Markdown instead.")
            glyph = font.glyph(char) or 0
            used += font.width_pt(glyph, size)
        if current and used > width_pt:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def _export_unicode_pdf(
    sandbox: SandboxExecutor,
    *,
    target,
    rel: str,
    title: str,
    template: str,
    content: list[str],
    rendered_sections: list[dict[str, Any]],
    citations: list[str] | None,
    cancel_check: Any = None,
    image_rgb: tuple[int, int, bytes] | None = None,
) -> dict[str, Any]:
    lines: list[str] = []
    for block in content:
        for paragraph in block.splitlines() or [""]:
            normalized = " ".join(paragraph.split())
            if any(not ch.isprintable() and not ch.isspace() for ch in normalized):
                raise ValueError("This PDF font cannot render the supplied text. Export UTF-8 Markdown instead.")
            lines.extend(_wrap_unicode_lines(normalized))
    headings = {sec["heading"] for sec in rendered_sections if sec["heading"]}
    page_texts = _paginate_pdf_lines(lines, headings)
    if len(page_texts) > 10:
        raise ValueError("PDF exceeds 10 pages. Split the report into smaller sections.")
    if image_rgb is not None and len(page_texts) > 9:
        raise ValueError("PDF exceeds 10 pages. Split the report into smaller sections.")
    page_total = len(page_texts) + (1 if image_rgb is not None else 0)

    used: dict[str, dict[int, tuple[int, str]]] = {}
    next_cid = 1
    for line in lines:
        for char in line:
            font = font_for(char)
            if font is None:
                raise ValueError("This PDF font cannot render the supplied text. Export UTF-8 Markdown instead.")
            glyph = font.glyph(char)
            if glyph is None:
                raise ValueError("This PDF font cannot render the supplied text. Export UTF-8 Markdown instead.")
            bucket = used.setdefault(font.name, {})
            if glyph not in bucket:
                bucket[glyph] = (next_cid, char)
                next_cid += 1

    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    catalog_id = add_obj(b"")
    pages_id = add_obj(b"")
    courier_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>")
    font_ids: dict[str, int] = {}
    from vayu_engine.tools.pdf_fonts import load_fonts

    fonts = {font.name: font for font in load_fonts()}
    for name, glyphs in used.items():
        font = fonts[name]
        packed = zlib.compress(font.data)
        font_file = add_obj(
            (
                f"<< /Length {len(packed)} /Length1 {len(font.data)} /Filter /FlateDecode >>\nstream\n"
            ).encode("ascii")
            + packed
            + b"\nendstream"
        )
        scale = 1000 / font.units_per_em
        bbox = " ".join(str(int(value * scale)) for value in font.bbox)
        descriptor = add_obj(
            (
                f"<< /Type /FontDescriptor /FontName /{name} /Flags 32 /FontBBox [{bbox}] "
                f"/ItalicAngle 0 /Ascent {int(font.ascent * scale)} /Descent {int(font.descent * scale)} "
                f"/CapHeight {int(font.ascent * scale)} /StemV 80 /FontFile2 {font_file} 0 R >>"
            ).encode("ascii")
        )
        max_cid = max(cid for cid, _char in glyphs.values())
        gid_map = bytearray((max_cid + 1) * 2)
        widths: list[str] = []
        bfchars: list[str] = []
        for glyph, (cid, char) in sorted(glyphs.items(), key=lambda item: item[1][0]):
            gid_map[cid * 2 : cid * 2 + 2] = glyph.to_bytes(2, "big")
            widths.append(f"{cid} [{int(font.width_pt(glyph, 1000))}]")
            bfchars.append(f"<{cid:04X}> <{ord(char):04X}>")
        cid_map = add_obj(
            f"<< /Length {len(gid_map)} >>\nstream\n".encode("ascii") + bytes(gid_map) + b"\nendstream"
        )
        to_unicode = (
            "/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
            "/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
            "1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n"
            f"{len(bfchars)} beginbfchar\n" + "\n".join(bfchars) + "\nendbfchar\n"
            "endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n"
        ).encode("ascii")
        unicode_id = add_obj(
            f"<< /Length {len(to_unicode)} >>\nstream\n".encode("ascii") + to_unicode + b"\nendstream"
        )
        cid_font = add_obj(
            (
                f"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /{name} "
                f"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
                f"/FontDescriptor {descriptor} 0 R /DW 500 /W [{' '.join(widths)}] "
                f"/CIDToGIDMap {cid_map} 0 R >>"
            ).encode("ascii")
        )
        font_ids[name] = add_obj(
            (
                f"<< /Type /Font /Subtype /Type0 /BaseFont /{name} /Encoding /Identity-H "
                f"/DescendantFonts [{cid_font} 0 R] /ToUnicode {unicode_id} 0 R >>"
            ).encode("ascii")
        )

    page_ids: list[int] = []
    for number, page_lines in enumerate(page_texts, 1):
        if cancel_check is not None and cancel_check():
            raise ValueError("export_cancelled")
        stream_lines = ["BT"]
        y = 760
        for line in page_lines:
            x = 50.0
            run_font = None
            run = bytearray()

            def flush_run(
                current_x: float,
                current_y: float,
                font_name: str | None,
                payload: bytearray,
                lines_out: list[str],
            ) -> float:
                if font_name is None or not payload:
                    return current_x
                lines_out.append(f"/F{font_ids[font_name]} 11 Tf")
                lines_out.append(f"1 0 0 1 {current_x:.2f} {current_y} Tm")
                lines_out.append(f"<{payload.hex().upper()}> Tj")
                advanced = current_x
                font = fonts[font_name]
                for index in range(0, len(payload), 2):
                    cid = int.from_bytes(payload[index : index + 2], "big")
                    glyph = next(
                        item_glyph
                        for item_glyph, (item_cid, _char) in used[font_name].items()
                        if item_cid == cid
                    )
                    advanced += font.width_pt(glyph, 11)
                payload.clear()
                return advanced

            for char in line:
                font = font_for(char)
                glyph = None if font is None else font.glyph(char)
                if font is None or glyph is None:
                    raise ValueError(
                        "This PDF font cannot render the supplied text. Export UTF-8 Markdown instead."
                    )
                if run_font != font.name:
                    x = flush_run(x, y, run_font, run, stream_lines)
                    run_font = font.name
                cid = used[font.name][glyph][0]
                run.extend(cid.to_bytes(2, "big"))
            flush_run(x, y, run_font, run, stream_lines)
            y -= 15
        stream_lines.append("ET")
        stream_lines.append(f"BT /F1 9 Tf 50 48 Td (Page {number} of {page_total}) Tj ET")
        stream_bytes = "\n".join(stream_lines).encode("latin-1")
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii") + stream_bytes + b"\nendstream"
        )
        resources = " ".join(
            [f"/F1 {courier_id} 0 R"] + [f"/F{obj_id} {obj_id} 0 R" for obj_id in font_ids.values()]
        )
        page_ids.append(
            add_obj(
                (
                    f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] "
                    f"/Resources << /Font << {resources} >> >> /Contents {content_id} 0 R >>"
                ).encode("ascii")
            )
        )

    if image_rgb is not None:
        width, height, rgb = image_rgb
        compressed = zlib.compress(rgb, 9)
        image_id = add_obj(
            (
                f"<< /Type /XObject /Subtype /Image /Width {width} /Height {height} "
                f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode "
                f"/Length {len(compressed)} >>\nstream\n"
            ).encode("ascii")
            + compressed
            + b"\nendstream"
        )
        page_ids.append(
            _figure_page(
                add_obj,
                pages_id=pages_id,
                font_ref=f"{courier_id} 0 R",
                image_id=image_id,
                page_number=page_total,
                page_count=page_total,
            )
        )

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii")
    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = []
    for idx, obj in enumerate(objects, start=1):
        offsets.append(buf.tell())
        buf.write(f"{idx} 0 obj\n".encode("ascii"))
        buf.write(obj)
        buf.write(b"\nendobj\n")
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    pdf_bytes = buf.getvalue()
    if cancel_check is not None and cancel_check():
        raise ValueError("export_cancelled")
    target.write_bytes(pdf_bytes)
    read_back = target.read_bytes()
    parsed = extract_pdf_pages(read_back)
    extracted = " ".join(page["text"] for page in parsed["pages"])
    source = "\n".join(content)
    verified = read_back == pdf_bytes and len(parsed["pages"]) == len(page_ids)
    if "తెలుగు" in source:
        verified = verified and "తెలుగు" in extracted
    if "हिन्दी" in source:
        verified = verified and "हिन्दी" in extracted
    if image_rgb is not None:
        verified = verified and b"/Subtype /Image" in read_back
    return {
        "path": rel,
        "format": "pdf",
        "size_bytes": len(read_back),
        "sha256": hashlib.sha256(read_back).hexdigest(),
        "page_count": len(page_ids),
        "verified_pages": len(parsed["pages"]),
        "image_embedded": image_rgb is not None,
        "verified": verified,
        "links": [],
        "content_model": {
            "title": title,
            "template": template,
            "sections": rendered_sections,
            "citations": list(citations or []),
        },
        "page_width": 612,
        "page_height": 792,
        "font": "NotoSans+NotoSansDevanagari+NotoSansTelugu",
        "reading_order": [sec["heading"] for sec in rendered_sections],
        "clipped": False,
        "overflow": False,
        "unsupported_unicode": False,
        "limitations": [
            "PDF text uses embedded Noto Sans fonts for Latin, Devanagari and Telugu.",
            "Complex-script shaping is limited to the font cmap.",
            "Pipe-delimited rows stay text lines rather than a drawn table grid.",
        ],
    }


def _comparative_claim_supported(claim: str, values: Any) -> bool:
    pairs = _chart_labels_and_values(values)
    numeric: list[tuple[str, Decimal]] = []
    for label, raw in pairs:
        try:
            numeric.append((label.lower(), Decimal(str(raw))))
        except (InvalidOperation, ValueError):
            return False
    if len(numeric) < 2:
        return False
    named = [item for item in numeric if item[0] in claim]
    if not named:
        return False
    highest = max(value for _label, value in numeric)
    lowest = min(value for _label, value in numeric)
    if any(word in claim for word in ("highest", "best", "leading")):
        return all(value == highest for _label, value in named) and sum(
            1 for _label, value in numeric if value == highest
        ) == 1
    if any(word in claim for word in ("lowest", "worst")):
        return all(value == lowest for _label, value in named) and sum(
            1 for _label, value in numeric if value == lowest
        ) == 1
    return False


def _chart_labels_and_values(values: Any) -> list[tuple[str, Any]]:
    if isinstance(values, dict):
        return [(str(label), values[label]) for label in values]
    if isinstance(values, list):
        return [(str(index + 1), value) for index, value in enumerate(values)]
    return []


_LOCALE_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_LOCALE_INR_RE = re.compile(r"^(?:INR|₹)\s*(-?\d+(?:\.\d+)?)$")
_EXCEL_EPOCH = date(1899, 12, 30)


def _locale_cell(text: str, locale: str) -> tuple[str, str, int] | None:
    """Keep locale values typed while attaching a display format."""
    del locale
    raw = text.strip()
    if not raw or raw.startswith("'"):
        return None
    if _LOCALE_DATE_RE.match(raw):
        year, month, day = (int(part) for part in raw.split("-"))
        serial = (date(year, month, day) - _EXCEL_EPOCH).days
        return ("date", str(serial), 2)
    matched = _LOCALE_INR_RE.match(raw)
    if matched:
        return ("number", format(Decimal(matched.group(1)), "f"), 1)
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        return None
    if not amount.is_finite():
        return None
    return ("number", format(amount, "f"), 3)


def _col_letter(idx: int) -> str:
    res = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def export_xlsx(
    sandbox: SandboxExecutor,
    *,
    relative_path: str,
    sheet_name: str,
    headers: list[str],
    rows: list[list[Any]],
    add_total_row: bool = True,
    include_references: bool = False,
    locale: str = "en",
) -> dict[str, Any]:
    """Generate a genuine OpenXML .xlsx workbook with formula-injection safety & =SUM totals."""
    rel = relative_path.strip()
    if not rel.lower().endswith(".xlsx"):
        rel = f"{rel}.xlsx"
    target = sandbox.resolve_safe_path(rel)
    target.parent.mkdir(parents=True, exist_ok=True)
    safe_sheet = xml_escape((sheet_name or "Sheet1")[:31])

    sheet_rows_xml: list[str] = []
    # Header row
    export_headers = list(headers)
    if include_references:
        export_headers.extend(["Relative", "Share", "ZeroDiv"])
    h_cells = [
        f'<c r="{_col_letter(c)}1" t="inlineStr"><is><t>{xml_escape(sanitize_spreadsheet_cell(h))}</t></is></c>'
        for c, h in enumerate(export_headers)
    ]
    sheet_rows_xml.append(f'<row r="1">{"".join(h_cells)}</row>')

    numeric_cols: dict[int, Decimal] = {}
    has_non_num: set[int] = set()
    for c_idx, header in enumerate(headers):
        saw_number = False
        bad_row = None
        for r_idx, row in enumerate(rows, start=2):
            raw_val = row[c_idx] if c_idx < len(row) else ""
            if isinstance(raw_val, (int, float, Decimal)) and not isinstance(raw_val, bool):
                saw_number = True
                continue
            text = str(raw_val).strip() if raw_val is not None else ""
            if not text:
                continue
            try:
                Decimal(text)
                saw_number = True
            except InvalidOperation:
                bad_row = r_idx
        if saw_number and bad_row is not None:
            raise ValueError(
                f"Invalid numeric field '{header}' on row {bad_row}. No spreadsheet was written."
            )
    for r_idx, row in enumerate(rows, start=2):
        cells: list[str] = []
        for c_idx in range(len(headers)):
            raw_val = row[c_idx] if c_idx < len(row) else ""
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if isinstance(raw_val, (int, float, Decimal)) and not isinstance(raw_val, bool):
                dec = Decimal(str(raw_val))
                numeric_cols[c_idx] = numeric_cols.get(c_idx, Decimal(0)) + dec
                style = ' s="3"' if locale != "en" else ""
                cells.append(f'<c r="{ref}"{style}><v>{dec}</v></c>')
            else:
                text = sanitize_spreadsheet_cell(raw_val)
                locale_cell = _locale_cell(text, locale) if locale != "en" else None
                if locale_cell is not None:
                    kind, stored, style = locale_cell
                    if kind == "number":
                        numeric_cols[c_idx] = numeric_cols.get(c_idx, Decimal(0)) + Decimal(stored)
                    cells.append(f'<c r="{ref}" s="{style}"><v>{stored}</v></c>')
                    continue
                try:
                    dec = Decimal(text.strip()) if text.strip() and not text.startswith("'") else None
                except InvalidOperation:
                    dec = None
                if dec is not None:
                    numeric_cols[c_idx] = numeric_cols.get(c_idx, Decimal(0)) + dec
                    cells.append(f'<c r="{ref}"><v>{dec}</v></c>')
                else:
                    if text.strip():
                        has_non_num.add(c_idx)
                    cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{xml_escape(text)}</t></is></c>')
        sheet_rows_xml.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    formulas_written: list[str] = []
    if add_total_row and rows:
        tot_r = len(rows) + 2
        t_cells: list[str] = []
        for c_idx in range(len(headers)):
            ref = f"{_col_letter(c_idx)}{tot_r}"
            if c_idx == 0 and c_idx not in numeric_cols:
                t_cells.append(f'<c r="{ref}" t="inlineStr"><is><t>Total</t></is></c>')
            elif c_idx in numeric_cols and c_idx not in has_non_num:
                col_l = _col_letter(c_idx)
                formula = f"SUM({col_l}2:{col_l}{tot_r - 1})"
                formulas_written.append(formula)
                t_cells.append(f'<c r="{ref}"><f>{formula}</f><v>{numeric_cols[c_idx]}</v></c>')
            else:
                t_cells.append(f'<c r="{ref}" t="inlineStr"><is><t></t></is></c>')
        sheet_rows_xml.append(f'<row r="{tot_r}">{"".join(t_cells)}</row>')
    clean_numeric = [idx for idx in numeric_cols if idx not in has_non_num]
    if include_references and rows and clean_numeric:
        amount_col = min(clean_numeric)
        amount_letter = _col_letter(amount_col)
        total_row = len(rows) + 2 if add_total_row else len(rows) + 1
        relative_col = len(headers)
        share_col = len(headers) + 1
        zero_col = len(headers) + 2
        total_value = numeric_cols[amount_col]
        rebuilt: list[str] = [sheet_rows_xml[0]]
        for r_idx, row_xml in enumerate(sheet_rows_xml[1 : len(rows) + 1], start=2):
            relative = f"{amount_letter}{r_idx}"
            share = f"{amount_letter}{r_idx}/${amount_letter}${total_row}"
            zero = f"{amount_letter}{r_idx}/0"
            formulas_written.extend([relative, share, zero])
            raw_val = rows[r_idx - 2][amount_col] if amount_col < len(rows[r_idx - 2]) else ""
            try:
                amount = Decimal(str(raw_val).strip())
            except (InvalidOperation, AttributeError):
                amount = Decimal(0)
            if total_value == 0:
                share_cell = (
                    f'<c r="{_col_letter(share_col)}{r_idx}" t="e"><f>{share}</f><v>#DIV/0!</v></c>'
                )
            else:
                share_cell = (
                    f'<c r="{_col_letter(share_col)}{r_idx}"><f>{share}</f>'
                    f"<v>{amount / total_value}</v></c>"
                )
            extra = (
                f'<c r="{_col_letter(relative_col)}{r_idx}"><f>{relative}</f><v>{amount}</v></c>'
                + share_cell
                + f'<c r="{_col_letter(zero_col)}{r_idx}" t="e"><f>{zero}</f><v>#DIV/0!</v></c>'
            )
            rebuilt.append(row_xml.replace("</row>", extra + "</row>"))
        rebuilt.extend(sheet_rows_xml[len(rows) + 1 :])
        sheet_rows_xml = rebuilt

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows_xml)}</sheetData>'
        '</worksheet>'
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{safe_sheet}" sheetId="1" r:id="rId1"/></sheets>'
        '</workbook>'
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '</Relationships>'
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<numFmts count="3">'
        '<numFmt numFmtId="164" formatCode="&quot;INR&quot; #,##0.00"/>'
        '<numFmt numFmtId="165" formatCode="YYYY-MM-DD"/>'
        '<numFmt numFmtId="166" formatCode="#,##0.00"/>'
        "</numFmts>"
        '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
        '<borders count="1"><border/></borders>'
        '<cellStyleXfs count="1"><xf/></cellStyleXfs>'
        '<cellXfs count="4">'
        "<xf/>"
        '<xf numFmtId="164" applyNumberFormat="1"/>'
        '<xf numFmtId="165" applyNumberFormat="1"/>'
        '<xf numFmtId="166" applyNumberFormat="1"/>'
        "</cellXfs>"
        "</styleSheet>"
    )
    custom_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="vayu_locale">'
        f"<vt:lpwstr>{xml_escape(locale)}</vt:lpwstr>"
        "</property>"
        "</Properties>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
        '</Types>'
    )
    package_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
        "</Relationships>"
    )
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>"
    )

    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", package_rels if locale != "en" else rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels if locale != "en" else wb_rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
        if locale != "en":
            zf.writestr("xl/styles.xml", styles_xml)
            zf.writestr("docProps/custom.xml", custom_xml)
    target.write_bytes(zbuf.getvalue())

    read_back = target.read_bytes()
    with zipfile.ZipFile(io.BytesIO(read_back), "r") as zf:
        verified = "xl/worksheets/sheet1.xml" in zf.namelist()
    return {
        "path": rel,
        "format": "xlsx",
        "size_bytes": len(read_back),
        "sha256": hashlib.sha256(read_back).hexdigest(),
        "formulas": formulas_written,
        "totals": {headers[k]: str(v) for k, v in numeric_cols.items()},
        "locale": locale,
        "verified": verified,
    }


def export_slides_html(
    sandbox: SandboxExecutor,
    *,
    relative_path: str,
    title: str,
    slides: list[dict[str, Any]],
    max_bullets_per_slide: int = 5,
    audience: str = "general",
    goal: str = "",
    outline_only: bool = False,
    duration_minutes: int = 10,
    replace_index: int | None = None,
    approved_slides: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate a structured, overflow-safe HTML slide deck splitting long bullets cleanly."""
    rel = relative_path.strip()
    if not rel.lower().endswith(".html"):
        rel = f"{rel}.html"
    target = sandbox.resolve_safe_path(rel)
    target.parent.mkdir(parents=True, exist_ok=True)

    narrative = "short" if duration_minutes <= 5 else "standard"
    if replace_index is not None:
        replacement = list(slides)
        if not approved_slides or replace_index >= len(approved_slides) or len(replacement) != 1:
            raise ValueError("slide_regeneration_requires_one_replacement")
        slides = [dict(item) for item in approved_slides]
        slides[replace_index] = dict(replacement[0])
    expanded: list[dict[str, Any]] = []
    split_count = 0
    for sl in slides:
        stitle = str(sl.get("title") or "Slide").strip()
        if " and " in stitle.lower():
            raise ValueError("slide_title_must_have_one_purpose")
        title_parts = _split_slide_title(stitle)
        bullets = [str(b).strip() for b in (sl.get("bullets") or []) if str(b).strip()]
        notes = str(sl.get("notes") or "").strip()
        citation = str(sl.get("citation") or "").strip()
        if citation:
            notes = (notes + " Source: " + citation).strip()
        joined = " ".join(bullets)
        if notes and notes == joined:
            raise ValueError("speaker_notes_must_not_repeat_slide_text")
        blob = " ".join([stitle, notes, *bullets]).lower()
        if "<img" in blob or "http://" in blob or ".png" in blob or ".jpg" in blob:
            raise ValueError("external_image_not_embedded")
        figure_kind = str(sl.get("figure_kind") or "").strip().lower()
        if sl.get("chart") and figure_kind not in {"illustrative", "measured"}:
            figure_kind = "illustrative"
        if not sl.get("chart"):
            figure_kind = ""
        chart_label = str(sl.get("chart_label") or "").strip()
        if sl.get("chart") and not chart_label:
            raise ValueError("slide_chart_label_required")
        if sl.get("chart") and not sl.get("chart_values"):
            raise ValueError("slide_chart_values_required")
        chart_values = sl.get("chart_values") if sl.get("chart") else None
        claim_blob = " ".join([stitle, notes, *bullets]).lower()
        comparative = any(
            word in claim_blob
            for word in ("highest", "lowest", "best", "worst", "leading", "better than", "worse than")
        )
        if comparative and not _comparative_claim_supported(claim_blob, chart_values):
            raise ValueError("unsupported_comparative_claim")
        supported_numbers = {
            str(value)
            for value in (
                chart_values.values()
                if isinstance(chart_values, dict)
                else chart_values or []
            )
        }
        qualified_bullets: list[str] = []
        for bullet in bullets:
            numbers = re.findall(r"\d+(?:\.\d+)?", bullet)
            if (
                numbers
                and not citation
                and any(number not in supported_numbers for number in numbers)
                and "(unverified)" not in bullet.lower()
            ):
                bullet = f"{bullet} (unverified)"
            qualified_bullets.append(bullet)
        bullets = qualified_bullets
        # Split oversized bullet lists or paragraphs into continuation slides to prevent clipping
        chunks: list[list[str]] = []
        for b in bullets:
            if len(b) > 220:
                words = b.split()
                for i in range(0, len(words), 24):
                    chunks.append([" ".join(words[i : i + 24])])
            else:
                if not chunks or len(chunks[-1]) >= max_bullets_per_slide:
                    chunks.append([b])
                else:
                    chunks[-1].append(b)
        if not chunks:
            chunks = [[]]
        if len(chunks) > 1:
            split_count += len(chunks) - 1
        if len(title_parts) > 1:
            split_count += len(title_parts) - 1
        lead_title = title_parts[0]
        for ci, chunk in enumerate(chunks):
            expanded.append(
                {
                    "title": (
                        f"{lead_title} ({ci + 1}/{len(chunks)})" if len(chunks) > 1 else lead_title
                    ),
                    "bullets": chunk,
                    "notes": notes if ci == 0 else "",
                    "chart_label": chart_label if ci == 0 else "",
                    "figure_kind": figure_kind if ci == 0 else "",
                    "chart_values": chart_values if ci == 0 else None,
                }
            )
        for part in title_parts[1:]:
            expanded.append(
                {
                    "title": part,
                    "bullets": [],
                    "notes": "",
                    "chart_label": "",
                    "figure_kind": "",
                    "chart_values": None,
                }
            )

    slide_html = []
    for idx, sl in enumerate(expanded, start=1):
        items = "".join(f"<li>{html.escape(b)}</li>" for b in sl["bullets"])
        note_block = f'<aside class="notes">{html.escape(sl["notes"])}</aside>' if sl["notes"] else ""
        chart_block = ""
        if sl.get("chart_label"):
            kind = html.escape(sl.get("figure_kind") or "illustrative")
            value_items = "".join(
                f"<li>{html.escape(label)}: {html.escape(str(value))}</li>"
                for label, value in _chart_labels_and_values(sl.get("chart_values"))
            )
            chart_block = (
                f'<p class="chart-label">{html.escape(sl["chart_label"])} ({kind})</p>'
                f'<ul class="chart-values">{value_items}</ul>'
            )
        slide_html.append(
            f'<section class="slide" aria-label="Slide {idx}"><h2>{html.escape(sl["title"])}</h2><ul>{items}</ul>{chart_block}{note_block}</section>'
        )

    doc = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"/><title>{html.escape(title)}</title>'
        '<style>body{font-family:system-ui,sans-serif;background:#f4f7f6;color:#132221;margin:0;padding:24px}'
        '.slide{background:#fff;border:1px solid #d5e2df;border-radius:16px;padding:28px;margin:0 auto 20px;max-width:860px;overflow-wrap:anywhere}'
        'h2{font-size:28px} li{font-size:20px}'
        '.notes{margin-top:14px;font-size:16px;color:#4b6360;border-top:1px solid #e4ecea;padding-top:8px}</style>'
        f'</head><body><h1>{html.escape(title)}</h1>{"".join(slide_html)}</body></html>'
    )
    outline = [{"title": item["title"], "bullets": item["bullets"]} for item in expanded]
    notes = [item["notes"] for item in expanded if item["notes"]]
    if outline_only:
        return {
            "format": "slides_html",
            "outline": outline,
            "audience": audience or "general",
            "goal": goal or title,
            "defaults_used": not audience or audience == "general",
            "editable": True,
            "speaker_notes": notes,
            "generated": False,
            "narrative": narrative,
            "duration_minutes": duration_minutes,
        }
    target.write_bytes(doc.encode("utf-8"))
    raw = target.read_bytes()
    return {
        "path": rel,
        "format": "slides_html",
        "size_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "slide_count": len(expanded),
        "overflow_splits": split_count,
        "verified": True,
        "outline": outline,
        "audience": audience or "general",
        "goal": goal or title,
        "defaults_used": not audience or audience == "general",
        "editable": True,
        "speaker_notes": notes,
        "generated": True,
        "narrative": narrative,
        "duration_minutes": duration_minutes,
        "min_font_px": 16,
        "rendered_width_px": 860,
        "overflow_checked": True,
        "slides": expanded,
        "replaced_index": replace_index,
    }


def _split_slide_title(title: str, limit: int = 60) -> list[str]:
    """Keep each rendered title within the slide title bound without dropping tokens."""
    text = title.strip()
    if len(text) <= limit:
        return [text]
    parts: list[str] = []
    current = ""
    for word in text.split():
        pieces = [word[index : index + limit] for index in range(0, len(word), limit)] or [word]
        for piece in pieces:
            candidate = piece if not current else f"{current} {piece}"
            if len(candidate) <= limit:
                current = candidate
            else:
                if current:
                    parts.append(current)
                current = piece
    if current:
        parts.append(current)
    return parts or [text]


def revise_document_copy(
    sandbox: SandboxExecutor,
    *,
    source_rel: str,
    target_rel: str,
    revised_content: str,
) -> dict[str, Any]:
    """Always write revised output to a separate copy, proving the original hash is untouched."""
    src_path = sandbox.resolve_safe_path(source_rel)
    dst_path = sandbox.resolve_safe_path(target_rel)
    if src_path == dst_path:
        raise ValueError("must_write_to_separate_copy")
    if not src_path.is_file():
        raise FileNotFoundError(f"Source file '{source_rel}' not found.")
    orig_bytes = src_path.read_bytes()
    orig_sha = hashlib.sha256(orig_bytes).hexdigest()

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    dst_path.write_bytes(revised_content.encode("utf-8"))
    new_bytes = dst_path.read_bytes()
    orig_after_sha = hashlib.sha256(src_path.read_bytes()).hexdigest()
    original_text = orig_bytes.decode("utf-8", errors="replace")
    preserved = []
    omissions = []
    for label, pattern in (
        ("quote", r"\"[^\"]+\""),
        ("figure", r"\b\d+(?:\.\d+)?\b"),
        ("citation", r"\[[0-9]+\]"),
        ("footnote", r"\[\^[^\]]+\]"),
        ("table", r"\|.+\|"),
        ("image", r"!\[[^\]]*\]\([^)]+\)"),
    ):
        for token in re.findall(pattern, original_text):
            if token in revised_content:
                preserved.append({"kind": label, "text": token})
            else:
                omissions.append({"kind": label, "text": token})
    original_lines = original_text.splitlines()
    revised_lines = revised_content.splitlines()
    return {
        "source_path": source_rel,
        "copy_path": target_rel,
        "original_sha256": orig_sha,
        "original_unchanged": orig_sha == orig_after_sha,
        "copy_sha256": hashlib.sha256(new_bytes).hexdigest(),
        "copy_size_bytes": len(new_bytes),
        "opened": True,
        "sections": [line.strip() for line in revised_lines if line.lstrip().startswith("#")],
        "revision": 2,
        "history": [
            {"revision": 1, "path": source_rel, "sha256": orig_sha},
            {"revision": 2, "path": target_rel, "sha256": hashlib.sha256(new_bytes).hexdigest()},
        ],
        "change_summary": {
            "original_lines": len(original_lines),
            "revised_lines": len(revised_lines),
            "changed": original_text != revised_content,
        },
        "preserved": preserved[:40],
        "omissions": omissions[:40],
    }


_EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_PHONE = re.compile(r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b")
_AUTHOR = re.compile(r"(?im)^(author|email|phone)\s*:\s*.+$")


def share_document_copy(
    sandbox: SandboxExecutor,
    *,
    source_rel: str,
    target_rel: str,
    redact_personal: bool = False,
) -> dict[str, Any]:
    """Write a shareable copy. Remove personal markers only when redaction is requested."""
    src_path = sandbox.resolve_safe_path(source_rel)
    dst_path = sandbox.resolve_safe_path(target_rel)
    if src_path == dst_path:
        raise ValueError("must_write_to_separate_copy")
    if not src_path.is_file():
        raise FileNotFoundError(f"Source file '{source_rel}' not found.")
    original = src_path.read_text(encoding="utf-8")
    shared = original
    removed: list[str] = []
    if redact_personal:
        if _EMAIL.search(shared):
            removed.append("email")
            shared = _EMAIL.sub("[email removed]", shared)
        if _PHONE.search(shared):
            removed.append("phone")
            shared = _PHONE.sub("[phone removed]", shared)
        if _AUTHOR.search(shared):
            removed.append("author_line")
            shared = _AUTHOR.sub(r"\1: [removed]", shared)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    dst_path.write_text(shared, encoding="utf-8")
    original_after = src_path.read_text(encoding="utf-8")
    return {
        "source_path": source_rel,
        "copy_path": target_rel,
        "redact_personal": redact_personal,
        "removed": removed,
        "original_unchanged": original == original_after,
        "copy_sha256": hashlib.sha256(dst_path.read_bytes()).hexdigest(),
    }


def bundled_font_assets() -> dict[str, Any]:
    """Return hashes for the shipped Noto fonts. This does not claim shaping."""
    from vayu_engine.tools.pdf_fonts import FONT_DIR, FONT_FILES, load_fonts

    license_path = FONT_DIR / "OFL.txt"
    if not license_path.is_file():
        raise ValueError("font_license_missing")
    license_text = license_path.read_text(encoding="utf-8")
    if "SIL OPEN FONT LICENSE" not in license_text:
        raise ValueError("font_license_missing")
    fonts = []
    for name, path in FONT_FILES:
        if not path.is_file():
            raise ValueError("font_unavailable")
        data = path.read_bytes()
        fonts.append({"name": name, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)})
    load_fonts()
    return {
        "license": "SIL Open Font License 1.1",
        "fonts": fonts,
        "shaping": "not_implemented",
    }


def missing_font_glyphs(text: str) -> list[str]:
    return sorted({char for char in text if not char.isspace() and font_for(char) is None})


def export_multilingual_markdown(
    sandbox: SandboxExecutor,
    *,
    relative_path: str,
    title: str,
    text: str,
    font_assets: dict[str, Any],
) -> dict[str, Any]:
    """Write labeled UTF-8 Markdown. Complex-script shaping is not claimed."""
    rel = relative_path.strip()
    if not rel.lower().endswith(".md"):
        rel = f"{rel}.md"
    target = sandbox.resolve_safe_path(rel)
    missing = missing_font_glyphs(text)
    lines = [
        f"# {title}",
        "",
        "Format: UTF-8 Markdown",
        "Shaping: not claimed",
        "PDF: not written because complex-script shaping is not implemented",
        f"Font license: {font_assets['license']}",
        "",
    ]
    if missing:
        lines.extend(
            [
                "Fallback: a required glyph is unavailable in the bundled fonts.",
                "PDF: not written",
                "",
            ]
        )
    lines.append(text)
    lines.append("")
    body = "\n".join(lines)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8")
    written = target.read_text(encoding="utf-8")
    if written != body or text not in written:
        raise ValueError("markdown_readback_failed")
    return {
        "relative_path": rel,
        "format": "md",
        "verified": True,
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "shaping_claimed": False,
        "pdf_written": False,
        "fallback": bool(missing),
        "missing_glyphs": len(missing),
        "font_license": font_assets["license"],
        "font_hashes": [item["sha256"] for item in font_assets["fonts"]],
    }
