"""Encrypted owner incident records for containment and rollback review."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken


class IncidentStoreError(RuntimeError):
    """Raised when the incident record cannot be read or written safely."""


class IncidentStore:
    def __init__(self, path: Path, fernet: Fernet) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fernet = fernet

    def load(self) -> list[dict[str, Any]]:
        try:
            encrypted = self.path.read_bytes()
        except FileNotFoundError:
            return []
        except OSError as exc:
            raise IncidentStoreError("incident_store_unavailable") from exc
        try:
            raw = json.loads(self._fernet.decrypt(encrypted).decode("utf-8"))
        except (InvalidToken, UnicodeDecodeError, json.JSONDecodeError, OSError) as exc:
            raise IncidentStoreError("incident_store_invalid") from exc
        if not isinstance(raw, dict) or raw.get("schema_version") != 1:
            raise IncidentStoreError("incident_store_invalid")
        records = raw.get("incidents")
        if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
            raise IncidentStoreError("incident_store_invalid")
        return records

    def save(self, incidents: list[dict[str, Any]]) -> None:
        payload = {"schema_version": 1, "incidents": incidents}
        encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        token = self._fernet.encrypt(encoded)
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
