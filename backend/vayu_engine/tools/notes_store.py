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
            old = self._notes, self._conversations, self._idempotency
            self._notes = self._notes.copy()
            self._conversations = self._conversations.copy()
            self._idempotency = self._idempotency.copy()
            try:
                result = fn(self, *args, **kwargs)
                self._save()
            except Exception:
                self._notes, self._conversations, self._idempotency = old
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
        self._idempotency: dict[str, dict[str, Any]] = {}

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
        for note in self._notes.values():
            if not isinstance(note.get("revision"), int) or note["revision"] < 1:
                note["revision"] = 1
        stored_keys = payload.get("idempotency") or {}
        if not isinstance(stored_keys, dict):
            raise TypeError("Invalid notes idempotency")
        self._idempotency = stored_keys

    def _save(self):
        raw = json.dumps(
            {
                "version": 1,
                "notes": self._notes,
                "conversations": self._conversations,
                "idempotency": self._idempotency,
            }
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
        self,
        *,
        account_id: str,
        title: str,
        content: str,
        tags: list[str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        clean_title = title.strip()[:120]
        clean_content = content[:12000]
        clean_tags = [t.strip()[:32] for t in (tags or []) if t.strip()][:10]
        if idempotency_key:
            slot = f"{account_id}\n{idempotency_key}"
            existing = self._idempotency.get(slot)
            if existing:
                note = self._notes.get(existing.get("note_id", ""))
                if (
                    note
                    and note["account_id"] == account_id
                    and (note["title"], note["content"], note["tags"])
                    == (clean_title, clean_content, clean_tags)
                ):
                    return dict(note)
                raise ValueError("key_reused")
        nid = f"note_{uuid.uuid4().hex[:10]}"
        now = _now_iso()
        note = {
            "note_id": nid,
            "account_id": account_id,
            "title": clean_title,
            "content": clean_content,
            "tags": clean_tags,
            "revision": 1,
            "created_at": now,
            "updated_at": now,
        }
        self._notes[nid] = note
        if idempotency_key:
            self._idempotency[f"{account_id}\n{idempotency_key}"] = {"note_id": nid}
        return dict(note)

    @_read
    def get_note(self, note_id: str, *, account_id: str) -> dict[str, Any]:
        note = self._notes.get(note_id)
        if not note or note["account_id"] != account_id:
            raise KeyError("note_not_found")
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
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        note = self._notes.get(note_id)
        if not note or note["account_id"] != account_id:
            raise KeyError("note_not_found")
        current = int(note.get("revision") or 1)
        if expected_revision is not None and expected_revision != current:
            raise ValueError("note_revision_conflict")
        note = self._notes[note_id] = note.copy()
        if title is not None:
            note["title"] = title.strip()[:120]
        if content is not None:
            note["content"] = content[:12000]
        if tags is not None:
            note["tags"] = [t.strip()[:32] for t in tags if t.strip()][:10]
        note["revision"] = current + 1
        note["updated_at"] = _now_iso()
        return dict(note)

    @_transaction
    def delete_note(self, note_id: str, *, account_id: str) -> bool:
        note = self._notes.get(note_id)
        if not note or note["account_id"] != account_id:
            raise KeyError("note_not_found")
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
            "turns": [],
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
        if not conv or conv["account_id"] != account_id:
            raise KeyError("conversation_not_found")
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

    @_transaction
    def delete_conversation(self, conversation_id: str, *, account_id: str) -> bool:
        conv = self._conversations.get(conversation_id)
        if not conv or conv["account_id"] != account_id:
            raise KeyError("conversation_not_found")
        del self._conversations[conversation_id]
        return True

    @_read
    def list_conversations(
        self,
        *,
        account_id: str,
        include_archived: bool = False,
        query: str = "",
        folder: str = "",
        updated_after: str = "",
    ) -> list[dict[str, Any]]:
        needle = query.strip().lower()
        folder_needle = folder.strip().lower()
        after = updated_after.strip()
        items = []
        for conv in self._conversations.values():
            if conv["account_id"] != account_id:
                continue
            if not include_archived and conv["archived"]:
                continue
            title = conv["title"].lower()
            folder_name = conv["folder"].lower()
            if needle and needle not in title and needle not in folder_name:
                continue
            if folder_needle and conv["folder"].lower() != folder_needle:
                continue
            if after and str(conv.get("updated_at") or "") < after:
                continue
            items.append(conv)
        items.sort(key=lambda c: (not c["pinned"], c["updated_at"]), reverse=False)
        listed = []
        for conv in items:
            view = dict(conv)
            view.pop("turns", None)
            listed.append(view)
        return listed

    @_transaction
    def append_conversation_turn(
        self,
        conversation_id: str,
        *,
        account_id: str,
        role: str,
        text: str,
    ) -> dict[str, Any]:
        conv = self._conversations.get(conversation_id)
        if not conv or conv["account_id"] != account_id:
            raise KeyError("conversation_not_found")
        clean_role = role.strip()[:16]
        clean_text = text.strip()[:1500]
        if clean_role not in {"user", "assistant"} or not clean_text:
            raise ValueError("invalid_conversation_turn")
        turns = [dict(item) for item in (conv.get("turns") or []) if isinstance(item, dict)]
        if len(turns) >= 40:
            raise ValueError("conversation_turn_limit")
        turns.append({"role": clean_role, "text": clean_text, "at": _now_iso()})
        updated = conv.copy()
        updated["turns"] = turns
        updated["updated_at"] = _now_iso()
        self._conversations[conversation_id] = updated
        return {"conversation_id": conversation_id, "turn_count": len(turns)}

    @_read
    def export_conversation(self, conversation_id: str, *, account_id: str) -> dict[str, Any]:
        conv = self._conversations.get(conversation_id)
        if not conv or conv["account_id"] != account_id:
            raise KeyError("conversation_not_found")
        turns = [dict(item) for item in (conv.get("turns") or []) if isinstance(item, dict)]
        return {
            "conversation_id": conversation_id,
            "title": conv["title"],
            "scope": "selected_conversation",
            "turns": turns,
            "turn_count": len(turns),
        }

    @_read
    def export_records(self) -> dict[str, list[dict[str, Any]]]:
        return {
            "notes": [dict(note) for note in self._notes.values()],
            "conversations": [dict(conv) for conv in self._conversations.values()],
        }

    @_transaction
    def restore_records(
        self,
        notes: list[dict[str, Any]],
        conversations: list[dict[str, Any]],
    ) -> dict[str, int]:
        restored_notes = 0
        restored_conversations = 0
        for note in notes:
            if not isinstance(note, dict) or not note.get("note_id") or not note.get("account_id"):
                raise ValueError("invalid_backup_notes")
            note_id = str(note["note_id"])
            if note_id not in self._notes:
                self._notes[note_id] = dict(note)
                restored_notes += 1
        for conv in conversations:
            if not isinstance(conv, dict) or not conv.get("conversation_id") or not conv.get("account_id"):
                raise ValueError("invalid_backup_conversations")
            conversation_id = str(conv["conversation_id"])
            if conversation_id not in self._conversations:
                self._conversations[conversation_id] = dict(conv)
                restored_conversations += 1
        return {"restored_notes": restored_notes, "restored_conversations": restored_conversations}
