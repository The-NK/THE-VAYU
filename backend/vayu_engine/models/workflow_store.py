"""Encrypted persistence for interrupted multi-tool workflows."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken


class WorkflowStoreError(RuntimeError):
    """Raised when a workflow checkpoint cannot be read or written safely."""


class WorkflowStore:
    """Stores account-scoped workflow checkpoints beside the other engine state."""

    def __init__(self, path: Path, fernet: Fernet) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fernet = fernet

    def load(self) -> dict[str, dict[str, Any]]:
        try:
            encrypted = self.path.read_bytes()
        except FileNotFoundError:
            return {}
        except OSError as exc:
            raise WorkflowStoreError("workflow_checkpoint_unavailable") from exc
        try:
            raw = json.loads(self._fernet.decrypt(encrypted).decode("utf-8"))
        except (InvalidToken, UnicodeDecodeError, json.JSONDecodeError, OSError) as exc:
            raise WorkflowStoreError("workflow_checkpoint_invalid") from exc
        if not isinstance(raw, dict) or raw.get("schema_version") != 1:
            raise WorkflowStoreError("workflow_checkpoint_invalid")
        records = raw.get("workflows")
        if not isinstance(records, dict) or not all(isinstance(item, dict) for item in records.values()):
            raise WorkflowStoreError("workflow_checkpoint_invalid")
        return records

    def save(self, workflows: dict[str, dict[str, Any]]) -> None:
        payload = {"schema_version": 1, "workflows": workflows}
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
