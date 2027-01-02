"""Platform matrix, version negotiation and unavailable capability states."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "P" * 36


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, VayuConfig]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client, cfg


def test_platform_matrix_versions_and_reconnect(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    client, cfg = _client(tmp_path, monkeypatch)
    caps = client.get("/capabilities").json()
    assert caps["production_verified"] is False
    assert caps["feature_flags"] == {
        "live_provider": False,
        "coding_execute": False,
        "messaging_send": False,
    }
    matrix = caps["platform_matrix"]
    assert matrix["backend"]["status"] == "available"
    assert matrix["browser"]["display_verified"] is False
    assert matrix["windows"]["native_verified"] is False
    assert matrix["android"]["status"] == "unavailable"
    assert "Android was not run" in matrix["android"]["reason"]
    research = next(item for item in caps["integrations"] if item["id"] == "browser.research")
    assert research["prerequisites"] == ["paired_account", "browser.research", "allowlisted_https"]
    assert research["writes"] is False
    provider = next(item for item in caps["integrations"] if item["id"] == "provider")
    assert provider["live_calls"] is False
    messaging = next(item for item in caps["tools"] if item["id"] == "apps.messaging")
    assert messaging["status"] == "unavailable"

    old = client.get("/version", headers={"x-vayu-client-version": "0.1.0"})
    assert old.status_code == 200
    assert old.json()["compatible"] is True
    current = client.get("/notes", headers={"x-vayu-client-version": "0.1.0"})
    assert current.status_code == 200
    unsupported = client.get("/notes", headers={"x-vayu-client-version": "9.9.9"})
    assert unsupported.status_code == 426
    assert unsupported.json()["detail"] == "upgrade_client"
    handshake = client.get("/version", headers={"x-vayu-client-version": "9.9.9"})
    assert handshake.status_code == 200
    assert handshake.json()["compatible"] is False
    assert handshake.json()["action_required"] == "upgrade_client"

    challenge = client.post("/pairing/challenge", json={"ttl_seconds": 60})
    assert challenge.status_code == 200
    refused = client.post(
        "/pairing/redeem",
        json={"code": challenge.json()["code"], "platform": "windows"},
    )
    assert refused.status_code == 422

    client.put(
        "/schedule-preferences",
        json={"quiet_start": "22:00", "quiet_end": "07:00", "timezone": "UTC"},
    )
    restarted = TestClient(create_app(cfg))
    token = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    restarted.headers["Authorization"] = f"Bearer {token}"
    prefs = restarted.get("/schedule-preferences").json()
    assert prefs["quiet_start"] == "22:00"
    assert prefs["timezone"] == "UTC"

    assert client.delete("/pairing").status_code == 200
    assert client.get("/notes").status_code == 401
    again = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert again.status_code == 200
    client.headers["Authorization"] = f"Bearer {again.json()['token']}"
    assert client.get("/notes").status_code == 200
