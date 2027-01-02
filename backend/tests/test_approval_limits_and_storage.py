"""Approval device binding, step limits, spend gates and failed commits."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_B_KEY = "B" * 36


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    phone = TestClient(app)
    other = TestClient(app)
    pc = TestClient(app)
    user_b = TestClient(app)
    _pair(phone, OWNER_KEY)
    _pair(other, OWNER_KEY)
    _pair(pc, OWNER_KEY)
    _pair(user_b, USER_B_KEY)
    phone.patch("/permissions/desktop.control", json={"granted": True})
    phone.patch("/permissions/calendar.events", json={"granted": True})
    phone.patch("/permissions/files.sandbox", json={"granted": True})
    pc.post("/desktop/poll", json={"enabled": True})
    return app, phone, other, pc, user_b, tmp_path


def _approve(client: TestClient, task: dict):
    return client.post(
        f"/tasks/{task['task_id']}/confirm",
        json={
            "approved": True,
            "approval_id": task["approval_id"],
            "approval_digest": task["approval_digest"],
            "plan_version": task["plan_version"],
        },
    )


def test_approved_job_cannot_be_consumed_by_a_second_device(world):
    _app, phone, other, pc, _user_b, _tmp = world
    task = phone.post(
        "/commands",
        json={"text": 'type "hello" in notepad', "device": "android", "mode": "agent"},
    ).json()
    assert task["status"] == "awaiting_confirmation"
    assert _approve(phone, task).json()["status"] == "executing"
    assert other.post("/desktop/poll", json={"enabled": True}).json()["job"] is None
    job = pc.post("/desktop/poll", json={"enabled": True}).json()["job"]
    assert job["action"] == "desktop_type"
    stolen = other.post(
        f"/desktop/jobs/{job['job_id']}/result",
        json={"outcome": "done", "detail": "Typed on the other device."},
    )
    assert stolen.status_code == 404
    assert phone.get(f"/tasks/{task['task_id']}").json()["status"] == "executing"
    done = pc.post(
        f"/desktop/jobs/{job['job_id']}/result",
        json={"outcome": "done", "detail": "Typed hello in Notepad."},
    )
    assert done.status_code == 200
    replay = pc.post(
        f"/desktop/jobs/{job['job_id']}/result",
        json={"outcome": "done", "detail": "Typed hello in Notepad."},
    )
    assert replay.status_code == 404
    assert _approve(phone, task).status_code == 400


def test_stale_approval_does_not_run_after_an_edit(world):
    _app, phone, _other, pc, _user_b, _tmp = world
    task = phone.post(
        "/commands",
        json={"text": 'type "hello" in notepad', "device": "android", "mode": "agent"},
    ).json()
    old = dict(task)
    edited = phone.patch(
        f"/tasks/{task['task_id']}/plan", json={"parameters": {"text": "bye"}}
    ).json()
    assert edited["plan_version"] == 2
    assert edited["status"] == "awaiting_confirmation"
    stale = _approve(phone, old)
    assert stale.status_code == 409
    assert pc.post("/desktop/poll", json={"enabled": True}).json()["job"] is None
    waiting = phone.get(f"/tasks/{task['task_id']}").json()
    assert waiting["plan_version"] == 2
    assert "bye" in (waiting.get("confirmation_prompt") or "")


def test_step_limit_reports_that_nothing_ran(world):
    _app, phone, _other, _pc, _user_b, _tmp = world
    text = "List events then List events then List events then List events then List events then List events"
    task = phone.post("/commands", json={"text": text, "mode": "agent"}).json()
    assert task["status"] == "failed"
    assert task["summary"] == "Too many steps. Nothing ran."
    listed = phone.post("/commands", json={"text": "List events", "mode": "agent"}).json()
    assert listed["status"] == "completed"
    assert "No events" in listed["summary"]


def test_plan_mode_does_not_write(world):
    _app, phone, _other, _pc, _user_b, tmp_path = world
    planned = phone.post(
        "/commands", json={"text": "Write note preview-only", "mode": "plan"}
    ).json()
    assert planned["status"] == "planned"
    assert "No actions executed" in planned["summary"]
    assert list(tmp_path.rglob("*.md")) == []


def test_owner_usage_is_an_estimate_and_hidden_from_other_accounts(world):
    app, phone, _other, _pc, user_b, _tmp = world
    phone.post("/providers/check", json={})
    usage = phone.get("/owner/usage")
    assert usage.status_code == 200
    body = usage.json()
    assert body["is_estimate"] is True
    assert body["reconciled_with_billing"] is False
    assert body["request_count"] >= 1
    assert any(item["model_id"] == "vayu-local-rules-v1" for item in body["models"])
    assert "prompt" not in str(body).lower()
    assert user_b.get("/owner/usage").status_code == 403
    updated = phone.patch(
        "/owner/budget",
        json={"per_task_limit_usd": 0, "hard_stop": True, "monthly_limit_usd": 1},
    )
    assert updated.status_code == 200
    assert user_b.patch("/owner/budget", json={"per_task_limit_usd": 9}).status_code == 403
    app.state.vayu.providers._configured_providers.add("openai_compatible")
    blocked = phone.post("/providers/check", json={"provider": "openai_compatible"}).json()
    assert blocked["status"] == "budget_exceeded"
    assert blocked["inference"] == "not_run"
    with pytest.raises(ValueError):
        app.state.vayu.providers.validate_structured_plan(
            '{"steps":[{"action_type":"calculate","summary":"x"}],"per_task_limit_usd":99}'
        )


def test_failed_note_commit_leaves_the_previous_note(world):
    _app, phone, _other, _pc, _user_b, tmp_path = world
    first = phone.post("/notes", json={"title": "Kept", "content": "original"}).json()
    notes_path = tmp_path / "notes.enc"
    notes_path.unlink()
    notes_path.mkdir()
    failed = phone.post("/notes", json={"title": "Lost", "content": "should not store"})
    assert failed.status_code == 503
    assert failed.json()["detail"] == "storage_commit_failed"
    notes_path.rmdir()
    listed = phone.get("/notes").json()
    assert [note["note_id"] for note in listed] == [first["note_id"]]
    assert listed[0]["content"] == "original"


def test_unwritable_checkpoint_refuses_the_command(world):
    _app, phone, _other, _pc, _user_b, tmp_path = world
    ready = phone.post("/commands", json={"text": "List events", "mode": "agent"})
    assert ready.status_code == 200
    checkpoint = tmp_path / "state_checkpoint.enc"
    assert checkpoint.exists()
    checkpoint.unlink()
    checkpoint.mkdir()
    refused = phone.post("/commands", json={"text": "Write note after-failure", "mode": "agent"})
    assert refused.status_code == 503
    assert refused.json()["detail"] == "checkpoint_recovery_required"
    assert list(tmp_path.rglob("*.md")) == []
    assert phone.get("/ready").json()["checkpoint_ok"] is False
