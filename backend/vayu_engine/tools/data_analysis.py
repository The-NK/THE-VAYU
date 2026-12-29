"""Deterministic CSV analysis, formula-injection neutralization, and SVG bar charts."""

from __future__ import annotations

import csv
import html
import io
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from typing import Any

MAX_CSV_ROWS = 5000
MAX_CSV_BYTES = 262_144
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_spreadsheet_cell(value: Any) -> str:
    """Neutralize spreadsheet formula injection (CSV/XLSX) by prefixing active leads."""
    text = "" if value is None else str(value)
    if text and text[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text


def _fmt_dec(val: Decimal) -> str:
    txt = format(val.normalize(), "f") if val != 0 else "0"
    if "." in txt:
        txt = txt.rstrip("0").rstrip(".")
    return txt


def _parse_decimal(raw: str) -> Decimal | None:
    cleaned = raw.strip().replace(",", "")
    if not cleaned:
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def analyze_csv(
    content: str,
    *,
    group_by: str | None = None,
    value_col: str | None = None,
) -> dict[str, Any]:
    """Validate CSV schema, detect missing/mixed/duplicate data, and compute Decimal summaries."""
    if len(content.encode("utf-8")) > MAX_CSV_BYTES:
        raise ValueError(f"csv_exceeds_limit:{MAX_CSV_BYTES}")
    reader = csv.reader(io.StringIO(content or ""))
    rows = list(reader)
    if not rows:
        return {
            "row_count": 0,
            "columns": [],
            "missing_counts": {},
            "mixed_type_columns": [],
            "duplicate_rows": 0,
            "summaries": {},
            "warnings": ["CSV is empty."],
            "transformations": [],
        }

    headers = [h.strip() or f"col_{i + 1}" for i, h in enumerate(rows[0])]
    data_rows = rows[1 : MAX_CSV_ROWS + 1]
    warnings: list[str] = []
    if len(rows) - 1 > MAX_CSV_ROWS:
        warnings.append(f"Row count capped at {MAX_CSV_ROWS} rows.")

    missing: dict[str, int] = {h: 0 for h in headers}
    numeric_vals: dict[str, list[Decimal]] = {h: [] for h in headers}
    string_counts: dict[str, int] = {h: 0 for h in headers}
    seen_rows: set[tuple[str, ...]] = set()
    duplicate_rows = 0
    malformed_rows = 0

    for row in data_rows:
        if len(row) != len(headers):
            malformed_rows += 1
        key = tuple(c.strip() for c in row)
        if key in seen_rows:
            duplicate_rows += 1
        else:
            seen_rows.add(key)
        for idx, h in enumerate(headers):
            cell = row[idx].strip() if idx < len(row) else ""
            if not cell or cell.lower() in {"null", "none", "n/a", "na"}:
                missing[h] += 1
                continue
            num = _parse_decimal(cell)
            if num is not None:
                numeric_vals[h].append(num)
            else:
                string_counts[h] += 1

    column_types: dict[str, str] = {}
    mixed_cols: list[str] = []
    summaries: dict[str, dict[str, Any]] = {}
    outliers: dict[str, list[str]] = {}

    for h in headers:
        nums = numeric_vals[h]
        strs = string_counts[h]
        if nums and strs:
            column_types[h] = "mixed"
            mixed_cols.append(h)
            warnings.append(f"Column '{h}' contains mixed numeric ({len(nums)}) and text ({strs}) values; text excluded from numeric totals.")
        elif nums:
            column_types[h] = "numeric"
        elif strs:
            column_types[h] = "text"
        else:
            column_types[h] = "empty"

        if nums:
            total = sum(nums, Decimal(0))
            mean = total / Decimal(len(nums))
            sorted_n = sorted(nums)
            median = sorted_n[len(sorted_n) // 2]
            summaries[h] = {
                "count": len(nums),
                "total": _fmt_dec(total),
                "mean": _fmt_dec(round(mean, 4)),
                "min": _fmt_dec(sorted_n[0]),
                "max": _fmt_dec(sorted_n[-1]),
                "median": _fmt_dec(median),
            }
            # Simple outlier check (> 3x median when median > 0 and >= 4 samples)
            if len(sorted_n) >= 4 and median > 0:
                found = [_fmt_dec(v) for v in sorted_n if v > median * Decimal(3)]
                if found:
                    outliers[h] = found

    if malformed_rows:
        warnings.append(f"{malformed_rows} row(s) had inconsistent column counts.")
    if duplicate_rows:
        warnings.append(f"{duplicate_rows} duplicate row(s) detected.")

    grouped: dict[str, str] = {}
    if group_by and value_col and group_by in headers and value_col in headers:
        g_idx = headers.index(group_by)
        v_idx = headers.index(value_col)
        buckets: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
        for row in data_rows:
            if len(row) <= max(g_idx, v_idx):
                continue
            label = row[g_idx].strip() or "(blank)"
            val = _parse_decimal(row[v_idx])
            if val is not None:
                buckets[label] += val
        grouped = {k: _fmt_dec(v) for k, v in sorted(buckets.items())}

    return {
        "row_count": len(data_rows),
        "columns": headers,
        "column_types": column_types,
        "missing_counts": missing,
        "mixed_type_columns": mixed_cols,
        "malformed_rows": malformed_rows,
        "duplicate_rows": duplicate_rows,
        "summaries": summaries,
        "outliers": outliers,
        "grouped_totals": grouped,
        "warnings": warnings,
        "transformations": [
            "Blank/null/NA cells counted in missing_counts and NOT imputed.",
            "Numeric aggregations computed with exact Decimal arithmetic.",
        ],
    }


def generate_svg_chart(
    *,
    title: str,
    labels: list[str],
    values: list[float],
    unit: str = "",
) -> dict[str, Any]:
    """Generate a deterministic zero-baseline SVG bar chart with explicit outlier labels."""
    if not labels or len(labels) != len(values):
        raise ValueError("labels_and_values_must_match")
    if len(labels) > 20:
        raise ValueError("max_20_bars")

    max_val = max((abs(v) for v in values), default=1.0) or 1.0
    sorted_abs = sorted(abs(v) for v in values)
    med = sorted_abs[len(sorted_abs) // 2] if sorted_abs else 0.0
    outliers = [labels[i] for i, v in enumerate(values) if med > 0 and len(values) >= 4 and abs(v) > med * 3]

    width, height = 640, 320
    pad_l, pad_r, pad_t, pad_b = 64, 24, 48, 60
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    bar_slot = plot_w / len(values)
    bar_w = max(12.0, bar_slot * 0.62)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{pad_l}" y="28" font-family="sans-serif" font-size="16" font-weight="700" fill="#132221">{html.escape(title)}</text>',
        f'<text x="12" y="{pad_t + plot_h / 2:.0f}" font-family="sans-serif" font-size="11" fill="#4b6360" transform="rotate(-90 12 {pad_t + plot_h / 2:.0f})">{html.escape(unit or "value")}</text>',
        f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{width - pad_r}" y2="{pad_t + plot_h}" stroke="#4b6360" stroke-width="1"/>',
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="#4b6360" stroke-width="1"/>',
        f'<text x="{pad_l - 8}" y="{pad_t + 6}" text-anchor="end" font-family="sans-serif" font-size="11" fill="#4b6360">{max_val:.1f}</text>',
        f'<text x="{pad_l - 8}" y="{pad_t + plot_h}" text-anchor="end" font-family="sans-serif" font-size="11" fill="#4b6360">0</text>',
    ]

    for i, (lbl, val) in enumerate(zip(labels, values, strict=True)):
        bar_h = (max(0.0, val) / max_val) * plot_h
        x = pad_l + i * bar_slot + (bar_slot - bar_w) / 2
        y = pad_t + plot_h - bar_h
        fill = "#b45309" if lbl in outliers else "#0f766e"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="4" fill="{fill}"/>')
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{max(pad_t + 10, y - 5):.1f}" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#132221">{val:g}{"*" if lbl in outliers else ""}</text>'
        )
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{pad_t + plot_h + 18}" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#132221">{html.escape(lbl[:12])}</text>'
        )

    if outliers:
        parts.append(
            f'<text x="{pad_l}" y="{height - 12}" font-family="sans-serif" font-size="10" fill="#b45309">* Outlier value(s) preserved honestly at full zero-baseline scale: {html.escape(", ".join(outliers))}</text>'
        )
    parts.append("</svg>")
    svg = "\n".join(parts)
    return {
        "svg": svg,
        "unit": unit,
        "zero_baseline": True,
        "outliers": outliers,
        "bar_count": len(values),
    }
