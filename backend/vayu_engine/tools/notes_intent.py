"""Deterministic personal-notes intent parsing for Ask, Plan and Agent modes."""

from __future__ import annotations

import re
from typing import Any

NOTE_ID = re.compile(r"\b(note_[a-f0-9]{10})\b", re.IGNORECASE)

WHICH_NOTE = re.compile(
    r"^(?:which|what)\s+note\s+(?:says|contains|has|mentions|includes)\s+(.+?)\??$",
    re.IGNORECASE,
)
SEARCH_NOTES = re.compile(
    r"^(?:search|find|look(?:\s+up)?)\s+(?:my\s+)?notes?\s+(?:for\s+)?(.+)$",
    re.IGNORECASE,
)
TELUGU_SEARCH = re.compile(
    r"^(?:ఏ నోట్(?:లో)?|నోట్స్(?:లో)? వెతుకు)\s+(.+)$",
)
HINDI_SEARCH = re.compile(
    r"^(?:कौन सा नोट|नोट्स खोजो)\s+(.+)$",
)
CHANGE_NOTE = re.compile(
    r"^(?:change|update|edit|set)\s+(?:the\s+)?(?:note\s+)?(.+?)\s+to\s+(.+)$",
    re.IGNORECASE,
)
FOLLOW_UP = re.compile(
    r"^(?:that same sample|the same sample|that sample|that note|the same note|"
    r"follow up(?: on that)?|what about that(?: sample| note)?)\??$",
    re.IGNORECASE,
)
SELECT_NOTE = re.compile(
    r"^(?:select|use|choose|pick)\s+(?:note\s+)?(note_[a-f0-9]{10})$",
    re.IGNORECASE,
)


def parse_notes_command(text: str) -> dict[str, Any] | None:
    raw = (text or "").strip()
    if not raw:
        return None
    if FOLLOW_UP.match(raw):
        return {"kind": "follow_up"}
    selected = SELECT_NOTE.match(raw)
    if selected:
        return {"kind": "select", "note_id": selected.group(1).lower()}
    for pattern in (WHICH_NOTE, SEARCH_NOTES, TELUGU_SEARCH, HINDI_SEARCH):
        match = pattern.match(raw)
        if match:
            return {"kind": "search", "query": match.group(1).strip().strip("\"'")}
    changed = CHANGE_NOTE.match(raw)
    if changed:
        target = changed.group(1).strip().strip("\"'")
        replacement = changed.group(2).strip().strip("\"'")
        note_id = NOTE_ID.search(target)
        return {
            "kind": "update",
            "target": target,
            "note_id": note_id.group(1).lower() if note_id else None,
            "content": replacement,
        }
    return None


def citation_for(note: dict[str, Any]) -> dict[str, Any]:
    return {
        "note_id": note["note_id"],
        "revision": int(note.get("revision") or 1),
        "title": note["title"],
        "excerpt": note["content"][:240],
        "updated_at": note["updated_at"],
    }


def format_citation(note: dict[str, Any]) -> str:
    cite = citation_for(note)
    return (
        f"Note {cite['note_id']} revision {cite['revision']} titled '{cite['title']}': "
        f"{cite['excerpt']}"
    )


def clarification_text(candidates: list[dict[str, Any]]) -> str:
    lines = [
        "Several notes match that request. Choose one by its stable id; display order is not used."
    ]
    for note in candidates:
        lines.append(
            f"- {note['note_id']} revision {int(note.get('revision') or 1)}: "
            f"{note['title']} — {note['content'][:80]}"
        )
    return " ".join(lines) if len(lines) == 1 else "\n".join(lines)
