"""Deterministic calculations for the documented application boundaries."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from math import ceil
from statistics import median

INDIA = timezone(timedelta(hours=5, minutes=30))


class BoundaryError(ValueError):
    """The supplied calculation inputs are outside the written contract."""


def split_windows(x, y, width, height, gap, share, min_a, min_b):
    if not (width > gap >= 0 and height > 0 and 0 < share < 100 and min(min_a, min_b) > 0):
        raise BoundaryError("invalid_geometry")
    available = width - gap
    first = available * share // 100
    second = available - first
    if first < min_a or second < min_b:
        return ["REPLAN", None, None]
    return ["REVIEW", [x, y, first, height], [x + first + gap, y, second, height]]


def pcm_packets(rate, channels, bits, frames, packet_ms):
    if rate <= 0 or channels <= 0 or bits not in {8, 16, 24, 32} or frames < 0 or packet_ms <= 0:
        raise BoundaryError("invalid_pcm")
    per_packet, residual = divmod(rate * packet_ms, 1000)
    if per_packet <= 0 or residual:
        raise BoundaryError("partial_frame_packet")
    blocks, tail = divmod(frames, per_packet)
    stride = channels * (bits // 8)
    return [blocks, tail * stride, frames * stride]


def clip_frames(start_ms, end_ms, fps_num, fps_den):
    if not (0 <= start_ms < end_ms and fps_num > 0 and fps_den > 0):
        raise BoundaryError("invalid_clip")
    rate = Fraction(fps_num, 1000 * fps_den)
    first = ceil(start_ms * rate)
    end = ceil(end_ms * rate)
    if first >= end:
        return [None, None, 0]
    return [first, end - 1, end - first]


def reminder_due(local, delay):
    if delay <= 0:
        raise BoundaryError("invalid_delay")
    origin = datetime.strptime(local, "%Y-%m-%d %H:%M")
    instant = (origin + timedelta(minutes=delay)).replace(tzinfo=INDIA)
    utc = instant.astimezone(UTC)
    return [
        instant.strftime("%Y-%m-%d %H:%M"),
        utc.strftime("%Y-%m-%d %H:%M"),
        instant.isoweekday(),
    ]


def _utf16_units(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


def replace_occurrence(text, find, which, changed):
    if not find or which < 1:
        raise BoundaryError("invalid_literal")
    parts = text.split(find)
    if which >= len(parts):
        raise BoundaryError("missing_occurrence")
    before = find.join(parts[:which])
    suffix = find.join(parts[which:])
    return [[_utf16_units(before), _utf16_units(before + find)], before + changed + suffix, _utf16_units(before + changed)]


def _shown(value: Decimal) -> str:
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if rounded == 0:
        rounded = abs(rounded)
    return format(rounded, ".2f")


def sheet_stats(cells):
    numbers = []
    blanks = bad = 0
    for cell in cells:
        if cell == "":
            blanks += 1
        elif re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,2})?", cell):
            numbers.append(Decimal(cell))
        else:
            bad += 1
    counts = [len(numbers), blanks, bad]
    if not numbers:
        return [counts, None, None]
    mean = sum(numbers) / len(numbers)
    return [counts, _shown(mean), _shown(Decimal(median(numbers)))]


def review_lease(session, version, age, limit, owner_ok, visible, consumed):
    if age < 0 or limit <= 0:
        raise BoundaryError("invalid_review_time")
    if not owner_ok or session != "current":
        return ["REFUSE", "owner", 0]
    if not visible:
        return ["HIDE", "locked", 0]
    if version != 7:
        return ["REFRESH", "revision", 0]
    if consumed:
        return ["REFUSE", "used", 0]
    if age >= limit:
        return ["REFRESH", "expired", 0]
    return ["ELIGIBLE", "current", limit - age]


SOLVERS = {
    "D01": split_windows,
    "D02": pcm_packets,
    "D03": clip_frames,
    "D04": reminder_due,
    "D05": replace_occurrence,
    "D06": sheet_stats,
    "D07": review_lease,
}


def calculate(group: str, args: list) -> list:
    solver = SOLVERS.get(group)
    if solver is None:
        raise BoundaryError("unknown_group")
    return solver(*args)
