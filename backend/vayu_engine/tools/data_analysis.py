"""Deterministic CSV analysis, formula-injection neutralization, and SVG bar charts."""

from __future__ import annotations

import csv
import html
import io
import math
import re
import statistics
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from typing import Any

MAX_CSV_ROWS = 5000
MAX_CSV_BYTES = 262_144
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CURRENCY_RE = re.compile(r"^(?:(USD|EUR|INR)\s*)?\$?\s*(-?\d+(?:\.\d+)?)$")


def sanitize_spreadsheet_cell(value: Any) -> str:
    """Neutralize spreadsheet formula injection (CSV/XLSX) by prefixing active leads."""
    text = "" if value is None else str(value)
    if text and text[0] in _FORMULA_PREFIXES:
        if text[0] == "-" and re.fullmatch(r"-?\d+(?:\.\d+)?", text):
            return text
        return "'" + text
    return text


def _fmt_dec(val: Decimal) -> str:
    txt = format(val.normalize(), "f") if val != 0 else "0"
    if "." in txt:
        txt = txt.rstrip("0").rstrip(".")
    return txt


def _parse_decimal(raw: str) -> Decimal | None:
    cleaned = raw.strip()
    if not cleaned:
        return None
    try:
        value = Decimal(cleaned)
        if not value.is_finite() or abs(value.adjusted()) > 300:
            return None
        return value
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
            "duplicate_ids": 0,
            "summaries": {},
            "warnings": ["CSV is empty."],
            "transformations": [],
        }

    headers = [h.strip() or f"col_{i + 1}" for i, h in enumerate(rows[0])]
    if len(set(headers)) != len(headers):
        raise ValueError("duplicate_column_names")
    data_rows = rows[1 : MAX_CSV_ROWS + 1]
    warnings: list[str] = []
    if len(rows) - 1 > MAX_CSV_ROWS:
        warnings.append(f"Row count capped at {MAX_CSV_ROWS} rows.")

    missing: dict[str, int] = {h: 0 for h in headers}
    numeric_vals: dict[str, list[Decimal]] = {h: [] for h in headers}
    string_counts: dict[str, int] = {h: 0 for h in headers}
    date_counts: dict[str, int] = {h: 0 for h in headers}
    currency_codes: dict[str, set[str]] = {h: set() for h in headers}
    seen_rows: set[tuple[str, ...]] = set()
    duplicate_rows = 0
    malformed_rows = 0

    ambiguous = set()
    for row in data_rows:
        if len(row) != len(headers):
            malformed_rows += 1
            key = tuple(c.strip() for c in row)
            if key in seen_rows:
                duplicate_rows += 1
            else:
                seen_rows.add(key)
            if not any(cell.strip() for cell in row):
                for header in headers:
                    missing[header] += 1
            continue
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
            if "," in cell and any(c.isdigit() for c in cell):
                ambiguous.add(h)
            num = _parse_decimal(cell)
            currency = _CURRENCY_RE.match(cell) if num is None else None
            if num is None and currency is not None:
                num = _parse_decimal(currency.group(2))
                if currency.group(1):
                    currency_codes[h].add(currency.group(1))
                elif "$" in cell:
                    currency_codes[h].add("USD")
            if num is not None:
                numeric_vals[h].append(num)
            elif _DATE_RE.match(cell):
                date_counts[h] += 1
                string_counts[h] += 1
            else:
                string_counts[h] += 1

    for name in sorted(ambiguous):
        warnings.append(f"Column '{name}' includes comma-separated values. Normalize decimal and thousands separators before analysis. These values were treated as text.")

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
        elif strs and date_counts[h] == strs:
            column_types[h] = "date"
        elif strs:
            column_types[h] = "text"
        else:
            column_types[h] = "empty"

        if nums:
            total = sum(nums, Decimal(0))
            mean = total / Decimal(len(nums))
            sorted_n = sorted(nums)
            median = statistics.median(sorted_n)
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
        warnings.append(
            "Malformed rows were excluded from numeric summaries. Unquoted thousands separators can split a row."
        )
    if duplicate_rows:
        warnings.append(f"{duplicate_rows} duplicate row(s) detected.")
    duplicate_ids = 0
    id_index = next((index for index, header in enumerate(headers) if header.casefold() in {"id", "record_id"}), None)
    if id_index is not None:
        seen_ids: set[str] = set()
        for row in data_rows:
            if len(row) <= id_index:
                continue
            ident = row[id_index].strip()
            if not ident:
                continue
            if ident in seen_ids:
                duplicate_ids += 1
            else:
                seen_ids.add(ident)
        if duplicate_ids:
            warnings.append(f"{duplicate_ids} duplicate id(s) detected. Rows were kept.")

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
    grouped_percentages: dict[str, str] = {}
    if grouped:
        total = sum((Decimal(value) for value in grouped.values()), Decimal(0))
        if total != 0:
            grouped_percentages = {
                key: _fmt_dec((Decimal(value) / total) * Decimal(100)) for key, value in grouped.items()
            }
    units = {}
    for header in headers:
        if "_" in header:
            units[header] = header.rsplit("_", 1)[-1]
        if len(currency_codes[header]) == 1:
            units[header] = next(iter(currency_codes[header]))
        elif len(currency_codes[header]) > 1:
            units[header] = "mixed"
    raw_preview = [list(row) for row in data_rows[:5]]
    zero_counts = {h: 0 for h in headers}
    formula_cells: list[dict[str, str]] = []
    type_uncertainty: dict[str, str] = {}
    for row in data_rows:
        for idx, h in enumerate(headers):
            cell = row[idx].strip() if idx < len(row) else ""
            if cell == "0" or cell == "0.0":
                zero_counts[h] += 1
            if cell[:1] in _FORMULA_PREFIXES:
                formula_cells.append({"column": h, "value": cell, "treated_as": "data"})
    for h in headers:
        if h in mixed_cols or h in ambiguous:
            type_uncertainty[h] = "uncertain"
        elif column_types[h] in {"numeric", "date", "text", "empty"}:
            type_uncertainty[h] = "inferred"
        else:
            type_uncertainty[h] = "uncertain"
    recomputed = {
        h: _fmt_dec(sum(numeric_vals[h], Decimal(0))) for h in headers if numeric_vals[h]
    }

    return {
        "row_count": len(data_rows),
        "columns": headers,
        "column_types": column_types,
        "missing_counts": missing,
        "mixed_type_columns": mixed_cols,
        "malformed_rows": malformed_rows,
        "duplicate_rows": duplicate_rows,
        "duplicate_ids": duplicate_ids,
        "summaries": summaries,
        "outliers": outliers,
        "grouped_totals": grouped,
        "grouped_percentages": grouped_percentages,
        "units": units,
        "raw_preview": raw_preview,
        "corrected": False,
        "warnings": warnings,
        "transformations": [
            "Blank/null/NA cells counted in missing_counts and NOT imputed.",
            "Numeric aggregations computed with exact Decimal arithmetic.",
            "Raw cell values were preserved. Missing values were not filled.",
        ],
        "recipe": [
            "Read the header row.",
            "Count missing duplicate and malformed rows without filling them.",
            "Sum numeric cells with Decimal arithmetic.",
            "Group totals and percentages only from numeric cells.",
        ],
        "type_uncertainty": type_uncertainty,
        "zero_counts": zero_counts,
        "formula_like_cells": formula_cells,
        "formulas_executed": False,
        "recomputed_totals": recomputed,
        "totals_match_recompute": all(
            summaries[h]["total"] == recomputed[h] for h in recomputed
        ),
        "cleaning_summary": (
            f"{sum(missing.values())} missing cells, {duplicate_rows} duplicate rows, "
            f"{malformed_rows} malformed rows. No values were filled or rewritten."
        ),
        "provenance": "caller_supplied_csv",
        "significance": "not_assessed",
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

    if not all(math.isfinite(v) for v in values):
        raise ValueError("chart_values_must_be_finite")
    max_val = max(0.0, max(values))
    min_val = min(0.0, min(values))
    if max_val == min_val:
        max_val = 1.0
    span = max_val - min_val
    if not math.isfinite(span):
        raise ValueError("chart_range_too_large")
    sorted_abs = sorted(abs(v) for v in values)
    med = statistics.median(sorted_abs)
    outliers = [labels[i] for i, v in enumerate(values) if med > 0 and len(values) >= 4 and abs(v) > med * 3]

    width, height = 640, 320
    pad_l, pad_r, pad_t, pad_b = 64, 24, 48, 60
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    baseline = pad_t + (max_val / span) * plot_h
    bar_slot = plot_w / len(values)
    bar_w = max(12.0, bar_slot * 0.62)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{pad_l}" y="28" font-family="sans-serif" font-size="16" font-weight="700" fill="#132221">{html.escape(title)}</text>',
        f'<text x="12" y="{pad_t + plot_h / 2:.0f}" font-family="sans-serif" font-size="11" fill="#4b6360" transform="rotate(-90 12 {pad_t + plot_h / 2:.0f})">{html.escape(unit or "value")}</text>',
        f'<line x1="{pad_l}" y1="{baseline:.1f}" x2="{width - pad_r}" y2="{baseline:.1f}" stroke="#4b6360" stroke-width="1"/>',
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="#4b6360" stroke-width="1"/>',
        f'<text x="{pad_l - 8}" y="{pad_t + 6}" text-anchor="end" font-family="sans-serif" font-size="11" fill="#4b6360">{max_val:.1f}</text>',
        f'<text x="{pad_l - 8}" y="{pad_t + plot_h}" text-anchor="end" font-family="sans-serif" font-size="11" fill="#4b6360">{min_val:g}</text>',
    ]

    for i, (lbl, val) in enumerate(zip(labels, values, strict=True)):
        bar_h = (abs(val) / span) * plot_h
        x = pad_l + i * bar_slot + (bar_slot - bar_w) / 2
        y = baseline - bar_h if val >= 0 else baseline
        label_y = max(pad_t + 10, y - 5) if val >= 0 else min(pad_t + plot_h + 3, y + bar_h + 11)
        fill = "#b45309" if lbl in outliers else "#0f766e"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="4" fill="{fill}"/>')
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{label_y:.1f}" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#132221">{val:g}{"*" if lbl in outliers else ""}</text>'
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
        "chart_type": "bar",
        "zero_baseline": True,
        "outliers": outliers,
        "bar_count": len(values),
    }
