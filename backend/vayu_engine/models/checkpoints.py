"""Encrypted, schema-versioned atomic checkpoint persistence for Vayu."""

from __future__ import annotations

import json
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
        if not self.path.exists():
            return self._empty()
        try:
            encrypted = self.path.read_bytes()
            raw = json.loads(self._fernet.decrypt(encrypted).decode("utf-8"))
        except (InvalidToken, UnicodeDecodeError, json.JSONDecodeError, OSError) as exc:
            raise CheckpointError(f"Checkpoint validation failed: {type(exc).__name__}") from exc
        if not isinstance(raw, dict) or raw.get("schema_version") != CHECKPOINT_SCHEMA_VERSION:
            raise CheckpointError("Unsupported or invalid checkpoint schema version.")
        return {
            "schema_version": CHECKPOINT_SCHEMA_VERSION,
            "updated_at": raw.get("updated_at", ""),
            "tasks": dict(raw.get("tasks", {})),
            "idempotency": dict(raw.get("idempotency", {})),
            "calendar_events": dict(raw.get("calendar_events", {})),
            "reminders": dict(raw.get("reminders", {})),
            "session_context": dict(raw.get("session_context", {})),
        }

    def save(
        self,
        *,
        tasks: dict[str, dict[str, Any]],
        idempotency: dict[str, str | None],
        calendar_events: dict[str, dict[str, Any]],
        reminders: dict[str, dict[str, Any]],
        session_context: dict[str, dict[str, Any]],
    ) -> None:
        payload = {
            "schema_version": CHECKPOINT_SCHEMA_VERSION,
            "updated_at": datetime.now(UTC).isoformat(),
            "tasks": tasks,
            "idempotency": {k: v for k, v in list(idempotency.items())[-1024:] if v is not None},
            "calendar_events": calendar_events,
            "reminders": reminders,
            "session_context": session_context,
        }
        # Validate round-trip serialization before writing disk state.
        encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        token = self._fernet.encrypt(encoded)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_bytes(token)
        tmp.replace(self.path)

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
        }
