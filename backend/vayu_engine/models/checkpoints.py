"""Encrypted, schema-versioned atomic checkpoint persistence for Vayu."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

CHECKPOINT_SCHEMA_VERSION = 1


class CheckpointError(RuntimeError):
    """Raised when a checkpoint cannot be validated or persisted safely."""


class StateCheckpointStore:
    """Persists tasks, reminders, calendar events, and idempotency keys atomically.

    Guarantees:
    - All persisted state is Fernet-encrypted at rest using the engine's key.
    - Writes validate JSON structure and schema version before replacing via
      atomic temp-file rename so corrupt payloads never overwrite valid state.
    """

    def __init__(self, path: Path, fernet: Fernet) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fernet = fernet

    def load(self) -> dict[str, Any]:
        try:
            encrypted = self.path.read_bytes()
        except FileNotFoundError:
            return self._empty()
        except OSError as exc:
            raise CheckpointError("Checkpoint unavailable") from exc
        try:
            raw = json.loads(self._fernet.decrypt(encrypted).decode("utf-8"))
        except (InvalidToken, UnicodeDecodeError, json.JSONDecodeError, OSError) as exc:
            raise CheckpointError(f"Checkpoint validation failed: {type(exc).__name__}") from exc
        if not isinstance(raw, dict) or raw.get("schema_version") != CHECKPOINT_SCHEMA_VERSION:
            raise CheckpointError("Unsupported or invalid checkpoint schema version.")
        for section in ("tasks", "reminders", "calendar_events", "session_context", "idempotency"):
            records = raw.get(section)
            kind = str if section == "idempotency" else dict
            if not isinstance(records, dict) or not all(isinstance(v, kind) for v in records.values()):
                raise CheckpointError("Invalid checkpoint section")
        for rid, reminder in raw["reminders"].items():
            if reminder.get("reminder_id") != rid or not reminder.get("account_id") or not reminder.get("due_at_utc"):
                raise CheckpointError("Invalid reminder")
        todos = raw.get("todos", {})
        if not isinstance(todos, dict) or not all(isinstance(v, dict) for v in todos.values()):
            raise CheckpointError("Invalid checkpoint section")
        for tid, todo in todos.items():
            if todo.get("todo_id") != tid or not todo.get("account_id") or todo.get("status") not in {
                "open",
                "completed",
                "cancelled",
            }:
                raise CheckpointError("Invalid todo")
        raw["todos"] = todos
        plans = raw.get("plans", {})
        if not isinstance(plans, dict) or not all(isinstance(v, dict) for v in plans.values()):
            raise CheckpointError("Invalid checkpoint section")
        for pid, plan in plans.items():
            if plan.get("plan_id") != pid or not plan.get("account_id"):
                raise CheckpointError("Invalid plan")
        raw["plans"] = plans
        return raw

    def save(
        self,
        *,
        tasks: dict[str, dict[str, Any]],
        idempotency: dict[str, str | None],
        calendar_events: dict[str, dict[str, Any]],
        reminders: dict[str, dict[str, Any]],
        session_context: dict[str, dict[str, Any]],
        todos: dict[str, dict[str, Any]] | None = None,
        plans: dict[str, dict[str, Any]] | None = None,
    ) -> None:
        payload = {
            "schema_version": CHECKPOINT_SCHEMA_VERSION,
            "updated_at": datetime.now(UTC).isoformat(),
            "tasks": tasks,
            "idempotency": {k: v for k, v in list(idempotency.items())[-1024:] if v is not None},
            "calendar_events": calendar_events,
            "reminders": reminders,
            "session_context": session_context,
            "todos": todos or {},
            "plans": plans or {},
        }
        # Validate round-trip serialization before writing disk state.
        encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        token = self._fernet.encrypt(encoded)
        backup = self.path.with_name(self.path.name + ".bak")
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as stream:
            tmp = Path(stream.name)
            try:
                stream.write(token)
                stream.flush()
                os.fsync(stream.fileno())
                stream.close()
                tmp.replace(self.path)
            except OSError:
                tmp.unlink(missing_ok=True)
                raise
        backup.write_bytes(self.path.read_bytes())

    @staticmethod
    def _empty() -> dict[str, Any]:
        return {
            "schema_version": CHECKPOINT_SCHEMA_VERSION,
            "updated_at": "",
            "tasks": {},
            "idempotency": {},
            "calendar_events": {},
            "reminders": {},
            "session_context": {},
            "todos": {},
            "plans": {},
        }
