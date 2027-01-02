"""Offline provider isolation and non-owner vault denial."""

from __future__ import annotations

import hashlib
import socket
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Q" * 36
USER_KEY = "R" * 36


def _digest(root: Path) -> str:
    digest = hashlib.sha256()
    if not root.exists():
        return digest.hexdigest()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def test_exec013_synthetic_keys_do_not_open_a_model_connection(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("OPENAI_API_KEY_1", "sk-synthetic-offline-0001")
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-gemini-offline")
    opened: list[str] = []
    real_connect = socket.create_connection

    def guarded(address, *args, **kwargs):
        opened.append(str(address))
        raise AssertionError(f"outbound connection {address}")

    monkeypatch.setattr(socket, "create_connection", guarded)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    answered = client.post("/commands", headers=headers, json={"text": "calculate 2 + 2", "mode": "ask"})
    assert answered.status_code == 200, answered.text
    assert "4" in answered.json()["summary"]
    assert opened == []
    monkeypatch.setattr(socket, "create_connection", real_connect)


def test_exec019_non_owner_cannot_add_a_vault_key(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    data = tmp_path / "data"
    cfg = VayuConfig(data_dir=data, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    user = TestClient(app)
    token = user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    before = _digest(data)
    denied = user.post(
        "/owner/credentials",
        headers=headers,
        json={
            "provider": "openai",
            "label": "blocked",
            "secret_value": "sk-user-should-not-store",
        },
    )
    assert denied.status_code == 403
    assert "sk-user-should-not-store" not in denied.text
    assert _digest(data) == before
