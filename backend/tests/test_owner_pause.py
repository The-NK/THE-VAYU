"""Owner pause stops new work and resume requires the recorded checkpoint."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "T" * 36
USER_KEY = "V" * 36


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_owner_pause_stops_new_work_and_resume_needs_checkpoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=key)
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    _pair(owner, OWNER_KEY)
    _pair(user, USER_KEY)
    owner.patch("/permissions/files.sandbox", json={"granted": True})
    created = owner.post("/notes", json={"title": "Kept", "content": "before pause"})
    assert created.status_code == 200
    planned = owner.post("/commands", json={"text": "List events", "mode": "plan"})
    assert planned.status_code == 200
    schedule = owner.post(
        "/schedules",
        json={
            "title": "Pause check",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T09:00:00+00:00",
        },
    )
    assert schedule.status_code == 200

    before = owner.get("/owner/agent-state").json()
    assert before["paused"] is False
    assert any(item["task_id"] == planned.json()["task_id"] for item in before["active_tasks"])
    assert any(item["schedule_id"] == schedule.json()["schedule_id"] for item in before["active_schedules"])
    assert user.post("/owner/pause").status_code == 403

    paused = owner.post("/owner/pause")
    assert paused.status_code == 200
    checkpoint_id = paused.json()["checkpoint_id"]
    assert checkpoint_id
    assert paused.json()["restart_command"] == "POST /owner/resume with the recorded checkpoint_id"
    assert owner.post("/commands", json={"text": "List events", "mode": "ask"}).status_code == 409
    assert owner.post("/commands", json={"text": "List events", "mode": "ask"}).json()["detail"] == "agent_paused"
    assert owner.post("/notes", json={"title": "Blocked", "content": "during pause"}).status_code == 409
    assert owner.post("/schedules/tick", json={"now_utc": "2026-12-30T09:05:00+00:00"}).status_code == 409
    kept = owner.get("/notes").json()
    assert any(item["title"] == "Kept" for item in kept)

    restarted = TestClient(create_app(cfg))
    _pair(restarted, OWNER_KEY)
    state = restarted.get("/owner/agent-state").json()
    assert state["paused"] is True
    assert state["checkpoint_id"] == checkpoint_id
    wrong = restarted.post("/owner/resume", json={"checkpoint_id": "wrong"})
    assert wrong.status_code == 409
    assert wrong.json()["detail"] == "checkpoint_mismatch"
    resumed = restarted.post("/owner/resume", json={"checkpoint_id": checkpoint_id})
    assert resumed.status_code == 200
    assert resumed.json()["paused"] is False
    assert restarted.post("/commands", json={"text": "List events", "mode": "ask"}).status_code == 200
