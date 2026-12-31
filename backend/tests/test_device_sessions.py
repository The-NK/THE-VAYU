"""Paired devices stay on the correct account and do not duplicate work."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36
USER_KEY = "Z" * 36


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    phone = TestClient(app)
    phone.headers["Authorization"] = (
        "Bearer " + phone.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    challenge = phone.post("/pairing/challenge", json={"ttl_seconds": 30}).json()
    redeemed = phone.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "desk",
            "platform": "browser",
        },
    )
    assert redeemed.status_code == 200
    desk = TestClient(app)
    desk.headers["Authorization"] = f"Bearer {redeemed.json()['token']}"
    other = TestClient(app)
    other.headers["Authorization"] = (
        "Bearer " + other.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    return phone, desk, other


def test_device_sessions_stay_bound_and_do_not_duplicate(world):
    phone, desk, other = world
    phone_me = phone.get("/session/me").json()
    desk_me = desk.get("/session/me").json()
    assert phone_me["account_id"] == "owner"
    assert desk_me["account_id"] == "owner"
    assert phone_me["device_id"] != desk_me["device_id"]
    devices = phone.get("/devices").json()
    by_id = {item["device_id"]: item for item in devices}
    assert by_id[phone_me["device_id"]]["account_id"] == "owner"
    assert by_id[desk_me["device_id"]]["platform"] == "browser"
    assert by_id[desk_me["device_id"]]["last_seen"]
    assert {item["account_id"] for item in other.get("/devices").json()} == {"user_b"}

    planned = phone.post(
        "/commands",
        json={"text": "List events", "mode": "plan", "device": "android"},
    ).json()
    task_id = planned["task_id"]
    assert planned["origin_device"] == "android"
    seen = desk.get(f"/tasks/{task_id}").json()
    assert seen["task_id"] == task_id
    assert seen["origin_device"] == "android"
    assert other.get(f"/tasks/{task_id}").status_code == 404

    first = phone.post(
        "/commands",
        headers={"Idempotency-Key": "device-once"},
        json={"text": "List events", "mode": "agent", "device": "android"},
    ).json()
    second = desk.post(
        "/commands",
        headers={"Idempotency-Key": "device-once"},
        json={"text": "List events", "mode": "agent", "device": "android"},
    ).json()
    assert second["task_id"] == first["task_id"]

    phone.patch("/permissions/apps.messaging", json={"granted": True})
    waiting = phone.post(
        "/commands",
        json={
            "text": "Send a message to John saying the sample is ready",
            "mode": "agent",
            "device": "android",
        },
    ).json()
    assert waiting["status"] == "awaiting_confirmation"
    confirmed = desk.post(
        f"/tasks/{waiting['task_id']}/confirm",
        json={
            "approved": True,
            "device": "desktop",
            "approval_id": waiting["approval_id"],
            "plan_version": waiting["plan_version"],
            "approval_digest": waiting["approval_digest"],
        },
    )
    assert confirmed.status_code == 200
    body = confirmed.json()
    assert body["task_id"] == waiting["task_id"]
    assert body["origin_device"] == "android"
    assert body["active_device"] == "desktop"
    assert "Nothing sent" in body["summary"]
    replay = desk.post(
        f"/tasks/{waiting['task_id']}/confirm",
        json={
            "approved": True,
            "device": "desktop",
            "approval_id": waiting["approval_id"],
            "plan_version": waiting["plan_version"],
            "approval_digest": waiting["approval_digest"],
        },
    )
    assert replay.status_code in {400, 403, 409, 422}

    phone.patch("/permissions/files.sandbox", json={"granted": True})
    planned_write = phone.post(
        "/commands",
        json={"text": "Write note DeviceBound", "mode": "plan", "device": "android"},
    ).json()
    executed = desk.post(
        f"/tasks/{planned_write['task_id']}/execute",
        json={"device": "desktop"},
    )
    assert executed.status_code == 409
    assert executed.json()["detail"] == "handoff_required"
    notes = phone.get("/notes", params={"q": "DeviceBound"}).json()
    assert notes == []
    own = phone.post(
        f"/tasks/{planned_write['task_id']}/execute",
        json={"device": "android"},
    )
    assert own.status_code == 200
    assert own.json()["status"] == "completed"

    assert phone.delete(f"/devices/{desk_me['device_id']}").status_code == 200
    assert desk.get("/session/me").status_code == 401
    assert phone.get("/session/me").status_code == 200
