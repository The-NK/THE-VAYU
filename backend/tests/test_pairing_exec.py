"""Pairing isolation and device revocation checks."""

from __future__ import annotations

import time

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "P" * 36
USER_KEY = "Q" * 36


def _world(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    )
    client = TestClient(app)
    return app, client


def _pair(client: TestClient, key: str) -> TestClient:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    paired = TestClient(client.app)
    paired.headers["Authorization"] = f"Bearer {token}"
    return paired


def test_exec181_owner_challenge_pairs_a_device_with_its_own_session(tmp_path, monkeypatch):
    _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
    redeemed = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "fresh-desk",
            "platform": "browser",
        },
    )
    assert redeemed.status_code == 200
    desk = TestClient(client.app)
    desk.headers["Authorization"] = f"Bearer {redeemed.json()['token']}"
    me = desk.get("/session/me").json()
    owner_me = owner.get("/session/me").json()
    assert me["device_id"] != owner_me["device_id"]
    assert me["account_id"] == "owner"


def test_exec182_expired_challenge_is_rejected(tmp_path, monkeypatch):
    _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 15}).json()
    time.sleep(16)
    expired = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "late",
            "platform": "browser",
        },
    )
    assert expired.status_code == 410
    assert expired.json()["detail"] == "challenge_expired"
    assert "token" not in expired.json()


def test_exec183_consumed_challenge_cannot_open_a_second_session(tmp_path, monkeypatch):
    _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
    first = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "first",
            "platform": "browser",
        },
    )
    assert first.status_code == 200
    replay = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "second",
            "platform": "browser",
        },
    )
    assert replay.status_code == 409
    assert replay.json()["detail"] == "challenge_used"
    assert "token" not in replay.json()


def test_exec184_challenge_for_account_a_is_rejected_for_account_b(tmp_path, monkeypatch):
    _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
    assert challenge["account_id"] == "owner"
    rejected = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "user_b",
            "device_name": "other-account",
            "platform": "browser",
        },
    )
    assert rejected.status_code == 403
    assert rejected.json()["detail"] == "wrong_account"
    assert "token" not in rejected.json()
    still_open = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "owner-desk",
            "platform": "browser",
        },
    )
    assert still_open.status_code == 200
    assert still_open.json()["token"]


def test_exec185_revoked_device_loses_requests_and_the_stream(tmp_path, monkeypatch):
    _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
    redeemed = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "desk",
            "platform": "browser",
        },
    )
    assert redeemed.status_code == 200
    desk = TestClient(client.app)
    desk.headers["Authorization"] = f"Bearer {redeemed.json()['token']}"
    desk_id = desk.get("/session/me").json()["device_id"]
    assert desk.get("/session/me").status_code == 200
    with client, desk.websocket_connect(
        "/ws/tasks",
        headers={
            "Origin": "http://127.0.0.1:8080",
            "Authorization": desk.headers["Authorization"],
        },
    ) as ws:
        assert owner.delete(f"/devices/{desk_id}").status_code == 200
        assert desk.get("/session/me").status_code == 401
        assert desk.get("/tasks").status_code == 401
        assert owner.get("/session/me").status_code == 200
        closed = ws.receive()
        assert closed["type"] == "websocket.close"
        assert closed["code"] == 4401
