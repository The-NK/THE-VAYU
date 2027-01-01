"""Minimal TrueType reader and PDF Type0 embedding for shipped Noto fonts."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

FONT_DIR = Path(__file__).resolve().parents[1] / "fonts"
FONT_FILES = (
    ("NotoSans", FONT_DIR / "NotoSans-Regular.ttf"),
    ("NotoSansDevanagari", FONT_DIR / "NotoSansDevanagari-Regular.ttf"),
    ("NotoSansTelugu", FONT_DIR / "NotoSansTelugu-Regular.ttf"),
)


def _u16(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset : offset + 2], "big")


def _i16(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset : offset + 2], "big", signed=True)


def _u32(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset : offset + 4], "big")


@dataclass(frozen=True)
class EmbeddedFont:
    name: str
    data: bytes
    units_per_em: int
    ascent: int
    descent: int
    bbox: tuple[int, int, int, int]
    cmap: dict[int, int]
    advances: list[int]

    def glyph(self, char: str) -> int | None:
        return self.cmap.get(ord(char))

    def width_pt(self, glyph_id: int, size: float) -> float:
        if glyph_id < 0 or glyph_id >= len(self.advances):
            advance = self.advances[0] if self.advances else self.units_per_em
        else:
            advance = self.advances[glyph_id]
        return advance * size / self.units_per_em


def _tables(data: bytes) -> dict[bytes, bytes]:
    count = _u16(data, 4)
    found: dict[bytes, bytes] = {}
    for index in range(count):
        record = 12 + index * 16
        tag = data[record : record + 4]
        offset = _u32(data, record + 8)
        length = _u32(data, record + 12)
        found[tag] = data[offset : offset + length]
    return found


def _cmap(table: bytes) -> dict[int, int]:
    count = _u16(table, 2)
    chosen = None
    for index in range(count):
        record = 4 + index * 8
        platform = _u16(table, record)
        encoding = _u16(table, record + 2)
        offset = _u32(table, record + 4)
        if (platform, encoding) in {(3, 10), (3, 1), (0, 3), (0, 4), (0, 6)}:
            chosen = offset
            if (platform, encoding) == (3, 10):
                break
    if chosen is None:
        raise ValueError("font_cmap_missing")
    fmt = _u16(table, chosen)
    mapping: dict[int, int] = {}
    if fmt == 4:
        seg_count = _u16(table, chosen + 6) // 2
        end_base = chosen + 14
        start_base = end_base + 2 + seg_count * 2
        delta_base = start_base + seg_count * 2
        range_base = delta_base + seg_count * 2
        for seg in range(seg_count):
            end = _u16(table, end_base + seg * 2)
            start = _u16(table, start_base + seg * 2)
            delta = _i16(table, delta_base + seg * 2)
            range_offset = _u16(table, range_base + seg * 2)
            for code in range(start, end + 1):
                if code == 0xFFFF:
                    continue
                if range_offset == 0:
                    glyph = (code + delta) & 0xFFFF
                else:
                    glyph_offset = range_base + seg * 2 + range_offset + (code - start) * 2
                    glyph = _u16(table, glyph_offset)
                    if glyph:
                        glyph = (glyph + delta) & 0xFFFF
                if glyph:
                    mapping[code] = glyph
    elif fmt == 12:
        groups = _u32(table, chosen + 12)
        for index in range(groups):
            base = chosen + 16 + index * 12
            start = _u32(table, base)
            end = _u32(table, base + 4)
            start_glyph = _u32(table, base + 8)
            for code in range(start, end + 1):
                mapping[code] = start_glyph + (code - start)
    else:
        raise ValueError("font_cmap_unsupported")
    return mapping


def _advances(hmtx: bytes, hhea: bytes, maxp: bytes) -> list[int]:
    metrics = _u16(hhea, 34)
    glyphs = _u16(maxp, 4)
    advances: list[int] = []
    last = 0
    for index in range(glyphs):
        if index < metrics:
            last = _u16(hmtx, index * 4)
        advances.append(last)
    return advances


@lru_cache(maxsize=1)
def load_fonts() -> tuple[EmbeddedFont, ...]:
    loaded: list[EmbeddedFont] = []
    for name, path in FONT_FILES:
        data = path.read_bytes()
        tables = _tables(data)
        head = tables[b"head"]
        hhea = tables[b"hhea"]
        loaded.append(
            EmbeddedFont(
                name=name,
                data=data,
                units_per_em=_u16(head, 18),
                ascent=_i16(hhea, 4),
                descent=_i16(hhea, 6),
                bbox=(
                    _i16(head, 36),
                    _i16(head, 38),
                    _i16(head, 40),
                    _i16(head, 42),
                ),
                cmap=_cmap(tables[b"cmap"]),
                advances=_advances(tables[b"hmtx"], hhea, tables[b"maxp"]),
            )
        )
    return tuple(loaded)


def font_for(char: str) -> EmbeddedFont | None:
    if char.isspace():
        for font in load_fonts():
            if font.glyph(char) is not None:
                return font
        return load_fonts()[0]
    for font in load_fonts():
        if font.glyph(char) is not None:
            return font
    return None


def require_glyphs(text: str) -> None:
    missing = sorted({char for char in text if not char.isspace() and font_for(char) is None})
    if missing:
        raise ValueError("This PDF font cannot render the supplied text. Export UTF-8 Markdown instead.")
