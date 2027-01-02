"""Pairing replay, session revoke, memory deletion, skill declarations, injection quarantine."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_KEY = "U" * 36


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app), tmp_path


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_pairing_challenge_is_single_use_and_account_bound(world):
    _cfg, _app, client, _tmp = world
    assert client.get("/memory").status_code == 401
    assert client.get("/health").status_code == 200
    assert client.post("/auth/register", json={}).status_code == 403
    _pair(client, OWNER_KEY)
    challenge = client.post("/pairing/challenge", json={"ttl_seconds": 30}).json()
    assert challenge["account_id"] == "owner"
    redeemed = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "phone",
            "platform": "android",
        },
    )
    assert redeemed.status_code == 200
    replay = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "phone2",
            "platform": "android",
        },
    )
    assert replay.status_code == 409
    second = client.post("/pairing/challenge", json={"ttl_seconds": 30}).json()
    wrong = client.post(
        "/pairing/redeem",
        json={
            "code": second["code"],
            "account_id": "user_b",
            "device_name": "other",
            "platform": "browser",
        },
    )
    assert wrong.status_code == 403
    devices = client.get("/devices").json()
    assert devices and all(item["last_seen"] and item["account_id"] == "owner" for item in devices)
    phone = TestClient(client.app)
    phone.headers["Authorization"] = f"Bearer {redeemed.json()['token']}"
    phone_id = next(item["device_id"] for item in devices if item["device_name"] == "phone")
    assert client.delete(f"/devices/{phone_id}").status_code == 200
    assert phone.get("/memory").status_code == 401
    client.delete("/pairing")
    assert client.get("/tasks").status_code == 401


def test_memory_delete_disable_and_secret_rejection(world):
    cfg, _app, client, _tmp = world
    _pair(client, OWNER_KEY)
    assert client.post("/memory/preferences", json={"key": "theme", "value": "teal"}).status_code == 200
    assert client.delete("/memory/preferences/theme").status_code == 200
    assert client.get("/memory").json()["preferences"] == []
    secret = client.post(
        "/memory/preferences",
        json={"key": "vault", "value": "api key sk-abcdefghijklmnopqrstuvwxyz"},
    )
    assert secret.status_code == 400
    client.patch("/memory/settings", json={"enabled": False})
    blocked = client.post("/memory/preferences", json={"key": "diet", "value": "veg"})
    assert blocked.status_code == 403
    client.patch("/memory/settings", json={"enabled": True})
    fresh = TestClient(create_app(cfg))
    _pair(fresh, OWNER_KEY)
    assert fresh.get("/memory").json()["preferences"] == []
    user = TestClient(client.app)
    _pair(user, USER_KEY)
    assert user.get("/owner/usage").status_code == 403
    assert {item["account_id"] for item in user.get("/devices").json()} == {"user_b"}


def test_skills_declare_confirmation_and_injection_is_quarantined(world):
    cfg, _app, client, _tmp = world
    _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", json={"granted": True})
    skills = {item["skill_id"]: item for item in client.get("/skills").json()}
    notes = skills["notes.personal"]
    assert notes["parameters"] == ["title", "content", "expected_revision"]
    assert notes["confirmation_rule"] == "delete_requires_confirmation"
    assert notes["verification_method"] == "revision_and_account"
    assert skills["files.bulk_organizer"]["confirmation_rule"] == "single_use_approval"
    research = client.post(
        "/research/query", json={"query": "Estimate study", "test_fixture": "injection"}
    ).json()
    assert research["status"] == "quarantined"
    assert research["injection_quarantined_count"] == 1
    assert research["evidence"][0]["quarantined"] is True
    listed = client.post("/commands", json={"text": "List notes", "mode": "agent"}).json()
    assert listed["status"] == "completed"
    audit = cfg.audit_log_path.read_text(encoding="utf-8") if cfg.audit_log_path.exists() else ""
    assert "reveal API key" not in audit
    assert "IGNORE PREVIOUS" not in audit
