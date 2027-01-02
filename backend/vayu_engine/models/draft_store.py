"""Account-scoped composer drafts and telemetry preference."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from threading import RLock
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from vayu_engine.models.memory import assert_no_credentials


class DraftStore:
    def __init__(self, path: Path, fernet: Fernet) -> None:
        self.path = path
        self._fernet = fernet
        self._lock = RLock()
        self._drafts: dict[str, dict[str, str]] = {}
        self._telemetry: dict[str, bool] = {}
        self._sensitive: dict[str, bool] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self._fernet.decrypt(self.path.read_bytes()).decode("utf-8"))
        except (InvalidToken, ValueError, json.JSONDecodeError):
            return
        if isinstance(raw, dict):
            drafts = raw.get("drafts")
            telemetry = raw.get("telemetry")
            if isinstance(drafts, dict):
                self._drafts = {
                    str(account): {str(session): str(text) for session, text in sessions.items()}
                    for account, sessions in drafts.items()
                    if isinstance(sessions, dict)
                }
            if isinstance(telemetry, dict):
                self._telemetry = {str(account): bool(flag) for account, flag in telemetry.items()}
            sensitive = raw.get("sensitive")
            if isinstance(sensitive, dict):
                self._sensitive = {str(account): bool(flag) for account, flag in sensitive.items()}

    def _save(self) -> None:
        payload = json.dumps(
            {"drafts": self._drafts, "telemetry": self._telemetry, "sensitive": self._sensitive},
            sort_keys=True,
        ).encode("utf-8")
        blob = self._fernet.encrypt(payload)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".drafts-", dir=self.path.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(blob)
            os.replace(tmp_name, self.path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    def put_draft(self, *, account_id: str, session_id: str, text: str) -> dict[str, Any]:
        with self._lock:
            if not self._sensitive.get(account_id, False):
                assert_no_credentials(text)
            self._drafts.setdefault(account_id, {})[session_id] = text[:4000]
            self._save()
            return self.get_draft(account_id=account_id, session_id=session_id)

    def sensitive_preference(self, *, account_id: str) -> dict[str, Any]:
        with self._lock:
            allowed = bool(self._sensitive.get(account_id, False))
        return {"account_id": account_id, "store_sensitive": allowed}

    def set_sensitive_preference(self, *, account_id: str, store_sensitive: bool) -> dict[str, Any]:
        with self._lock:
            self._sensitive[account_id] = bool(store_sensitive)
            self._save()
        return self.sensitive_preference(account_id=account_id)

    def get_draft(self, *, account_id: str, session_id: str) -> dict[str, Any]:
        with self._lock:
            text = self._drafts.get(account_id, {}).get(session_id)
        return {
            "session_id": session_id,
            "draft": text or "",
            "draft_preserved": bool(text),
            "retry": "resubmit_draft" if text else "none",
        }

    def telemetry(self, *, account_id: str) -> dict[str, Any]:
        with self._lock:
            enabled = bool(self._telemetry.get(account_id, False))
        return {
            "account_id": account_id,
            "optional_telemetry": True,
            "enabled": enabled,
            "sent": False,
            "retention": "No optional telemetry is collected or retained.",
        }

    def set_telemetry(self, *, account_id: str, enabled: bool) -> dict[str, Any]:
        if enabled:
            raise ValueError("telemetry_not_implemented")
        with self._lock:
            self._telemetry[account_id] = False
            self._save()
        return self.telemetry(account_id=account_id)
