"""Drafts survive a failed request, and sensitive drafts need an explicit preference."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "F" * 36
SECRET_DRAFT = "api key sk-abcdefghijklmnopqrstuvwxyz"


def test_failed_request_keeps_draft_and_sensitive_draft_needs_preference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    client.headers["Authorization"] = (
        "Bearer " + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    saved = client.put("/drafts", json={"session_id": "compose_fail", "text": "Keep after failure"})
    assert saved.status_code == 200
    failed = client.post("/commands", json={"text": "List events", "mode": "ask", "extra": True})
    assert failed.status_code == 422
    kept = client.get("/drafts/compose_fail").json()
    assert kept["draft"] == "Keep after failure"
    assert kept["draft_preserved"] is True

    blocked = client.put("/drafts", json={"session_id": "compose_secret", "text": SECRET_DRAFT})
    assert blocked.status_code == 422
    assert blocked.json()["detail"] == "sensitive_draft"
    assert client.get("/drafts/compose_secret").json()["draft"] == ""
    assert client.get("/drafts/preferences").json()["store_sensitive"] is False

    allowed = client.put("/drafts/preferences", json={"store_sensitive": True})
    assert allowed.status_code == 200
    assert allowed.json()["store_sensitive"] is True
    stored = client.put("/drafts", json={"session_id": "compose_secret", "text": SECRET_DRAFT})
    assert stored.status_code == 200
    assert stored.json()["draft"] == SECRET_DRAFT
