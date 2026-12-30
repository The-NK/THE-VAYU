"""Account-scoped personal notes CRUD/search and conversation organization store."""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import UTC, datetime
from functools import wraps
from pathlib import Path
from threading import RLock
from typing import Any

from cryptography.fernet import Fernet


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _transaction(fn):
    """Serialize writers and publish changes only after successful replacement."""

    @wraps(fn)
    def wrapped(self, *args, **kwargs):
        with self._lock:
            old = self._notes, self._conversations
            self._notes, self._conversations = self._notes.copy(), self._conversations.copy()
            try:
                result = fn(self, *args, **kwargs)
                self._save()
            except Exception:
                self._notes, self._conversations = old
                raise
            return result

    return wrapped


def _read(fn):
    @wraps(fn)
    def wrapped(self, *args, **kwargs):
        with self._lock:
            return fn(self, *args, **kwargs)

    return wrapped


class NotesAndConversationsStore:
    """Strictly account-scoped notes and conversation metadata manager."""

    def __init__(self, path: Path, cipher: Fernet) -> None:
        self._lock = RLock()
        self._path = path
        self._cipher = cipher
        self._notes: dict[str, dict[str, Any]] = {}
        self._conversations: dict[str, dict[str, Any]] = {}

        try:
            raw = path.read_bytes()
        except FileNotFoundError:
            return
        payload = json.loads(cipher.decrypt(raw))
        if payload["version"] != 1:
            raise ValueError("Unsupported notes version")
        for field, id_key in (("notes", "note_id"), ("conversations", "conversation_id")):
            for key, record in payload[field].items():
                if key != record[id_key] or not record["account_id"]:
                    raise ValueError("Invalid notes record")
        self._notes, self._conversations = payload["notes"], payload["conversations"]

    def _save(self):
        raw = json.dumps(
            {"version": 1, "notes": self._notes, "conversations": self._conversations}
        ).encode()
        token = self._cipher.encrypt(raw)
        with tempfile.NamedTemporaryFile(dir=self._path.parent, delete=False) as stream:
            temp = Path(stream.name)
            try:
                stream.write(token)
                stream.flush()
                os.fsync(stream.fileno())
                stream.close()
                temp.replace(self._path)
            except Exception:
                temp.unlink(missing_ok=True)
                raise

    # --- Notes ---
    @_transaction
    def create_note(
        self, *, account_id: str, title: str, content: str, tags: list[str] | None = None
    ) -> dict[str, Any]:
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

    @_read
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

    @_transaction
    def update_note(
        self,
        note_id: str,
        *,
        account_id: str,
        title: str | None = None,
        content: str | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        note = self._notes.get(note_id)
        if not note:
            raise KeyError("note_not_found")
        if note["account_id"] != account_id:
            raise PermissionError("forbidden")
        note = self._notes[note_id] = note.copy()
        if title is not None:
            note["title"] = title.strip()[:120]
        if content is not None:
            note["content"] = content[:12000]
        if tags is not None:
            note["tags"] = [t.strip()[:32] for t in tags if t.strip()][:10]
        note["updated_at"] = _now_iso()
        return dict(note)

    @_transaction
    def delete_note(self, note_id: str, *, account_id: str) -> bool:
        note = self._notes.get(note_id)
        if not note:
            raise KeyError("note_not_found")
        if note["account_id"] != account_id:
            raise PermissionError("forbidden")
        del self._notes[note_id]
        return True

    # --- Conversations ---
    @_transaction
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

    @_transaction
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
        conv = self._conversations[conversation_id] = conv.copy()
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

    @_read
    def list_conversations(
        self, *, account_id: str, include_archived: bool = False
    ) -> list[dict[str, Any]]:
        items = [
            c
            for c in self._conversations.values()
            if c["account_id"] == account_id and (include_archived or not c["archived"])
        ]
        items.sort(key=lambda c: (not c["pinned"], c["updated_at"]), reverse=False)
        return [dict(c) for c in items]
