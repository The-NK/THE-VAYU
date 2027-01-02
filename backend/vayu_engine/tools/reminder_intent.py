"""Typed reminder commands. Ambiguous clock times ask before any write."""

from __future__ import annotations

import re
from typing import Any

_CREATE = re.compile(
    r"^(?:create reminder|set a reminder(?: for)?)\s+(.+?)\s+at\s+"
    r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?)\s+([A-Za-z]+/[A-Za-z0-9_+\-]+)$",
    re.IGNORECASE,
)
_CANCEL = re.compile(r"^cancel reminder\s+(rem_[a-z0-9]+)$", re.IGNORECASE)
_EDIT = re.compile(
    r"^change reminder\s+(rem_[a-z0-9]+)\s+to\s+"
    r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?)$",
    re.IGNORECASE,
)
_AMBIGUOUS = re.compile(
    r"\bremind(?:er)?\b.*\bat\s+\d{1,2}(?::\d{2})?\b(?!\s*(?:am|pm)\b)",
    re.IGNORECASE,
)


def parse_reminder_command(text: str) -> dict[str, Any] | None:
    raw = (text or "").strip()
    lower = raw.lower()
    if lower in {"list reminders", "show reminders"}:
        return {"action": "list_reminders"}
    created = _CREATE.fullmatch(raw)
    if created:
        return {
            "action": "create_reminder",
            "title": created.group(1).strip(),
            "due_at": created.group(2),
            "timezone": created.group(3),
        }
    cancelled = _CANCEL.fullmatch(raw)
    if cancelled:
        return {"action": "cancel_reminder", "reminder_id": cancelled.group(1)}
    edited = _EDIT.fullmatch(raw)
    if edited:
        return {
            "action": "edit_reminder",
            "reminder_id": edited.group(1),
            "due_at": edited.group(2),
        }
    if _AMBIGUOUS.search(raw) and not re.search(r"\b(?:am|pm)\b", lower):
        return {
            "action": "clarify_reminder",
            "prompt": "Say AM or PM, the date, and the timezone before I schedule that reminder.",
        }
    if re.search(r"\bremind(?:er| me)\b", lower):
        return {
            "action": "clarify_reminder",
            "prompt": "Give the reminder title, an exact local time, and a timezone such as Asia/Kolkata.",
        }
    return None
