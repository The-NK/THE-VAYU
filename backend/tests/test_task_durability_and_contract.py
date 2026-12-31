"""Task IDs, cancellation, quota handoff, restart state and API limits."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36


def _pair(client: TestClient) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    phone = TestClient(app)
    pc = TestClient(app)
    _pair(phone)
    _pair(pc)
    phone.patch("/permissions/files.sandbox", json={"granted": True})
    phone.patch("/permissions/desktop.control", json={"granted": True})
    phone.patch("/permissions/calendar.events", json={"granted": True})
    pc.post("/desktop/poll", json={"enabled": True})
    return cfg, app, phone, pc, tmp_path


def test_task_ids_idempotency_cancel_and_single_claim(world):
    _cfg, _app, phone, pc, tmp_path = world
    first = phone.post(
        "/commands",
        headers={"Idempotency-Key": "durability-1"},
        json={"text": "Write note Stable", "mode": "agent"},
    ).json()
    replay = phone.post(
        "/commands",
        headers={"Idempotency-Key": "durability-1"},
        json={"text": "Write note Stable", "mode": "agent"},
    ).json()
    assert first["task_id"].startswith("tsk_")
    assert first["steps"][0]["step_id"].startswith("stp_")
    assert replay["task_id"] == first["task_id"]
    assert first["status"] == "completed"
    assert len(list(tmp_path.rglob("*.md"))) == 1

    opened = phone.post(
        "/commands", json={"text": "open notepad", "device": "android", "mode": "agent"}
    ).json()
    assert opened["status"] == "executing"
    assert opened["steps"][0]["status"] == "running"
    cancelled = phone.post(f"/tasks/{opened['task_id']}/cancel").json()
    assert cancelled["status"] == "cancelled"
    assert "No further actions" in cancelled["summary"]
    assert pc.post("/desktop/poll", json={"enabled": True}).json()["job"] is None

    waiting = phone.post(
        "/commands",
        json={"text": 'type "hello" in notepad', "device": "android", "mode": "agent"},
    ).json()
    body = {
        "approved": True,
        "approval_id": waiting["approval_id"],
        "approval_digest": waiting["approval_digest"],
        "plan_version": waiting["plan_version"],
    }
    confirmed = phone.post(f"/tasks/{waiting['task_id']}/confirm", json=body).json()
    assert confirmed["status"] == "executing"
    assert phone.post(f"/tasks/{waiting['task_id']}/confirm", json=body).status_code == 400
    job = pc.post("/desktop/poll", json={"enabled": True}).json()["job"]
    assert job["action"] == "desktop_type"
    assert pc.post("/desktop/poll", json={"enabled": True}).json()["job"] is None
    busy = phone.post("/commands", json={"text": "open notepad", "device": "android"}).json()
    assert busy["status"] == "failed"
    assert "Nothing ran" in busy["summary"]


def test_quota_handoff_restart_and_uncertain_state(world):
    cfg, app, phone, pc, tmp_path = world
    providers = app.state.vayu.providers
    providers.catalog["gpt-4o-mini"].enabled = True
    providers.catalog["gpt-4o-mini"].configured = True
    providers.classify_http_error(
        429, retry_after=30, quota_exhausted=True, provider="openai_compatible", model="gpt-4o-mini"
    )
    held = phone.post("/commands", json={"text": "Write note QuotaHold", "mode": "agent"}).json()
    assert held["status"] == "blocked"
    assert "saved and not executed" in held["summary"]
    assert held["context_snapshot"]["dispatch_count"] == 0
    assert list(tmp_path.rglob("*.md")) == []

    providers.catalog["gpt-4o-mini"].enabled = False
    done = phone.post("/commands", json={"text": "Write note Kept", "mode": "agent"}).json()
    waiting = phone.post(
        "/commands",
        json={"text": 'type "hello" in notepad', "device": "android", "mode": "agent"},
    ).json()
    fresh = create_app(cfg)
    restored_done = fresh.state.vayu.orchestrator.tasks[done["task_id"]]
    restored_wait = fresh.state.vayu.orchestrator.tasks[waiting["task_id"]]
    assert restored_done.status.value == "completed"
    assert restored_wait.status.value == "awaiting_confirmation"
    assert restored_wait.approval_id == waiting["approval_id"]
    assert fresh.state.vayu.tools.desktop._jobs == {}

    phone.post(
        f"/tasks/{waiting['task_id']}/confirm",
        json={
            "approved": True,
            "approval_id": waiting["approval_id"],
            "approval_digest": waiting["approval_digest"],
            "plan_version": waiting["plan_version"],
        },
    )
    pc.post("/desktop/poll", json={"enabled": True})
    again = create_app(cfg)
    interrupted = again.state.vayu.orchestrator.tasks[waiting["task_id"]]
    assert interrupted.status.value == "uncertain"
    assert "Check the result" in interrupted.summary
    client = TestClient(again)
    _pair(client)
    verified = client.post(f"/tasks/{waiting['task_id']}/verify").json()
    assert verified["status"] == "uncertain"


def test_health_payload_limit_and_malformed_command(world):
    _cfg, _app, phone, _pc, _tmp = world
    health = phone.get("/health").json()
    assert set(health) == {"status", "agent", "version", "tagline"}
    assert phone.get("/ready").json() == {"status": "ready", "checkpoint_ok": True}
    version = phone.get("/version").json()
    assert version["api_version"] == "0.4.0"
    huge = phone.post(
        "/commands",
        content=b'{"text":"' + b"a" * 20000 + b'"}',
        headers={"Content-Type": "application/json"},
    )
    assert huge.status_code == 413
    assert huge.json()["detail"] == "payload_too_large"
    bad = phone.post("/commands", json={"text": "List events", "mode": "agent", "extra": True})
    assert bad.status_code == 422
    diag = str(phone.get("/diagnostics").json())
    assert OWNER_KEY not in diag
    phone.post("/commands", json={"text": "List events", "mode": "plan"})
    token = phone.headers["Authorization"].split(" ", 1)[1]
    with phone.websocket_connect(
        f"/ws/tasks?token={token}&last_seq=0", headers={"Origin": "http://127.0.0.1:8080"}
    ) as ws:
        event = ws.receive_json()
    assert event["version"] == "1.0"
    assert event["seq"] >= 1
    assert "account_id" in event
