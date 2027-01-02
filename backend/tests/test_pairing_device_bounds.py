"""Pairing challenges stay short-lived, account-bound, and separately revocable."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "P" * 36
USER_KEY = "Q" * 36
SECRET = "sk-pairing-device-secret-value"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    client = TestClient(app)
    return app, client


def _pair(client: TestClient, key: str) -> TestClient:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    paired = TestClient(client.app)
    paired.headers["Authorization"] = f"Bearer {token}"
    return paired


def _redeem(client: TestClient, code: str, account_id: str, name: str) -> object:
    return client.post(
        "/pairing/redeem",
        json={
            "code": code,
            "account_id": account_id,
            "device_name": name,
            "platform": "browser",
        },
    )


def test_pairing_challenge_expiry_revoke_and_client_secret_boundary(world):
    _app, client = world
    owner = _pair(client, OWNER_KEY)
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 15}).json()
    assert challenge["account_id"] == "owner"
    assert challenge["expires_at"]
    assert challenge["code"]
    wrong = _redeem(client, challenge["code"], "user_b", "other")
    assert wrong.status_code == 403
    assert wrong.json()["detail"] == "wrong_account"
    redeemed = _redeem(client, challenge["code"], "owner", "desk")
    assert redeemed.status_code == 200
    replay = _redeem(client, challenge["code"], "owner", "desk-again")
    assert replay.status_code == 409
    assert replay.json()["detail"] == "challenge_used"

    expiring = owner.post("/pairing/challenge", json={"ttl_seconds": 15}).json()
    time.sleep(16)
    expired = _redeem(client, expiring["code"], "owner", "late")
    assert expired.status_code == 410
    assert expired.json()["detail"] == "challenge_expired"

    desk = TestClient(client.app)
    desk.headers["Authorization"] = f"Bearer {redeemed.json()['token']}"
    owner_id = owner.get("/session/me").json()["device_id"]
    desk_id = desk.get("/session/me").json()["device_id"]
    assert owner_id != desk_id
    with client, desk.websocket_connect(
        "/ws/tasks",
        headers={
            "Origin": "http://127.0.0.1:8080",
            "Authorization": desk.headers["Authorization"],
        },
    ) as ws:
        assert owner.delete(f"/devices/{desk_id}").status_code == 200
        assert desk.get("/session/me").status_code == 401
        assert owner.get("/session/me").status_code == 200
        assert ws.receive() == {
            "type": "websocket.close",
            "code": 4401,
            "reason": "session_expired",
        }

    created = owner.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "pair-bound", "secret_value": SECRET, "models": []},
    )
    assert created.status_code == 200
    visible = {
        "session": owner.get("/session/me").json(),
        "devices": owner.get("/devices").json(),
        "models": owner.get("/models").json(),
        "pair": redeemed.json(),
    }
    dumped = json.dumps(visible)
    assert SECRET not in dumped
    assert OWNER_KEY not in dumped
    assert "secret" not in dumped
