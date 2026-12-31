"""Local reminder times converted to UTC without guessing an offset."""

from __future__ import annotations

from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class ReminderTimeError(ValueError):
    """A reminder time that cannot be stored as one UTC instant."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def reminder_utc(value: str, timezone: str) -> str:
    try:
        zone = ZoneInfo(timezone)
        if len(value) < 16:
            raise ValueError
        date = datetime.fromisoformat(value)
        if date.tzinfo is not None:
            return date.astimezone(UTC).isoformat()
        candidates = {date.replace(tzinfo=zone, fold=fold).astimezone(UTC) for fold in (0, 1)}
        valid = [d for d in candidates if d.astimezone(zone).replace(tzinfo=None) == date]
    except (ValueError, OverflowError, ZoneInfoNotFoundError) as exc:
        raise ReminderTimeError("invalid_datetime_or_timezone") from exc
    if not valid:
        raise ReminderTimeError("nonexistent_local_time_choose_another_time")
    if len(valid) > 1:
        raise ReminderTimeError("ambiguous_local_time_specify_utc_offset")
    return valid[0].isoformat()
