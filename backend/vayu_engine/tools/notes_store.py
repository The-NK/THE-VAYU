"""Account-scoped personal notes CRUD/search and conversation organization store."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


class NotesAndConversationsStore:
    """Strictly account-scoped notes and conversation metadata manager."""

    def __init__(self) -> None:
        self._notes: dict[str, dict[str, Any]] = {}
        self._conversations: dict[str, dict[str, Any]] = {}

    # --- Notes ---
    def create_note(self, *, account_id: str, title: str, content: str, tags: list[str] | None = None) -> dict[str, Any]:
        nid = f"note_{uuid.uuid4().hex[:10]}"
        now = _now_iso()
        note = {
            "note_id": nid,
            "account_id": account_id,
            "title": title.strip()[:120],
            "content": content[:12000],
            "tags": [t.strip()[:32] for t in (tags or []) if t.strip()][:10],
            "created_at": now,
            "updated_at": now,
        }
        self._notes[nid] = note
        return dict(note)

    def list_notes(self, *, account_id: str, query: str = "") -> list[dict[str, Any]]:
        q = query.strip().lower()
        items = [n for n in self._notes.values() if n["account_id"] == account_id]
        if q:
            items = [
                n
                for n in items
                if q in n["title"].lower()
                or q in n["content"].lower()
                or any(q in t.lower() for t in n["tags"])
            ]
        items.sort(key=lambda n: n["updated_at"], reverse=True)
        return [dict(n) for n in items]

    def update_note(
        self, note_id: str, *, account_id: str, title: str | None = None, content: str | None = None, tags: list[str] | None = None
    ) -> dict[str, Any]:
        note = self._notes.get(note_id)
        if not note:
            raise KeyError("note_not_found")
        if note["account_id"] != account_id:
            raise PermissionError("forbidden")
        if title is not None:
            note["title"] = title.strip()[:120]
        if content is not None:
            note["content"] = content[:12000]
        if tags is not None:
            note["tags"] = [t.strip()[:32] for t in tags if t.strip()][:10]
        note["updated_at"] = _now_iso()
        return dict(note)

    def delete_note(self, note_id: str, *, account_id: str) -> bool:
        note = self._notes.get(note_id)
        if not note:
            raise KeyError("note_not_found")
        if note["account_id"] != account_id:
            raise PermissionError("forbidden")
        del self._notes[note_id]
        return True

    # --- Conversations ---
    def create_conversation(
        self, *, account_id: str, title: str = "New topic", folder: str = ""
    ) -> dict[str, Any]:
        cid = f"conv_{uuid.uuid4().hex[:10]}"
        now = _now_iso()
        conv = {
            "conversation_id": cid,
            "account_id": account_id,
            "title": (title or "New topic").strip()[:120],
            "folder": folder.strip()[:48],
            "pinned": False,
            "archived": False,
            "created_at": now,
            "updated_at": now,
        }
        self._conversations[cid] = conv
        return dict(conv)

    def update_conversation(
        self,
        conversation_id: str,
        *,
        account_id: str,
        title: str | None = None,
        folder: str | None = None,
        pinned: bool | None = None,
        archived: bool | None = None,
    ) -> dict[str, Any]:
        conv = self._conversations.get(conversation_id)
        if not conv:
            raise KeyError("conversation_not_found")
        if conv["account_id"] != account_id:
            raise PermissionError("forbidden")
        if title is not None:
            conv["title"] = title.strip()[:120]
        if folder is not None:
            conv["folder"] = folder.strip()[:48]
        if pinned is not None:
            conv["pinned"] = bool(pinned)
        if archived is not None:
            conv["archived"] = bool(archived)
        conv["updated_at"] = _now_iso()
        return dict(conv)

    def list_conversations(self, *, account_id: str, include_archived: bool = False) -> list[dict[str, Any]]:
        items = [
            c
            for c in self._conversations.values()
            if c["account_id"] == account_id and (include_archived or not c["archived"])
        ]
        items.sort(key=lambda c: (not c["pinned"], c["updated_at"]), reverse=False)
        return [dict(c) for c in items]
