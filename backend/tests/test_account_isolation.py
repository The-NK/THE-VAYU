"""AX-21.1 draft/memory/export isolation and AX-21.3 sign-out late replies."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_B_KEY = "B" * 36


def _make_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(
        env="development",
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        cors_origins=("http://localhost:8080",),
    )
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ax211_draft_memory_and_export_stay_with_owner(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    assert client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True}).status_code == 200

    draft = client.post("/commands", headers=owner, json={"text": "List events", "mode": "plan"})
    pref = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "owner-draft", "value": "OWNER-MARKER-AX21"},
    )
    note = client.post(
        "/notes",
        headers=owner,
        json={"title": "Owner draft", "content": "OWNER-NOTE-MARKER"},
    )
    exported = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "md",
            "relative_path": "out/owner-export",
            "title": "Owner",
            "content": "OWNER-EXPORT-MARKER",
        },
    )
    assert draft.status_code == 200
    assert pref.status_code == 200
    assert note.status_code == 200
    assert exported.status_code == 200

    owner_export = app.state.vayu.sandbox.workspace_dir / "out/owner-export.md"
    before_bytes = owner_export.read_bytes()
    before_prefs = app.state.vayu.memory.export_all("owner")["preferences"]
    before_notes = app.state.vayu.notes_store.list_notes(account_id="owner")
    before_tasks = [task.task_id for task in app.state.vayu.orchestrator.tasks.values() if task.account_id == "owner"]

    assert "OWNER-MARKER-AX21" not in client.get("/memory/export", headers=user_b).text
    assert client.get(f"/notes/{note.json()['note_id']}", headers=user_b).status_code == 404
    assert (
        client.patch(
            f"/notes/{note.json()['note_id']}",
            headers=user_b,
            json={"content": "stolen", "expected_revision": 1},
        ).status_code
        == 404
    )
    foreign_task = client.get(f"/tasks/{draft.json()['task_id']}", headers=user_b)
    missing_task = client.get("/tasks/tsk_missing", headers=user_b)
    assert foreign_task.status_code == 404
    assert missing_task.status_code == 404
    assert foreign_task.json() == missing_task.json()
    assert client.delete("/memory/preferences/owner-draft", headers=user_b).status_code == 404
    assert client.delete("/memory", headers=user_b).status_code == 200

    overwrite = client.post(
        "/artifacts/export",
        headers=user_b,
        json={
            "format": "md",
            "relative_path": "out/owner-export",
            "title": "B",
            "content": "B-OVERWRITE",
        },
    )
    generated = client.post(
        "/artifacts/generate",
        headers=user_b,
        json={
            "relative_path": "out/owner-export.md",
            "title": "B",
            "content": "B-GENERATE",
            "format": "md",
        },
    )
    assert overwrite.status_code == 200
    assert generated.status_code == 200
    assert owner_export.read_bytes() == before_bytes
    assert b"OWNER-EXPORT-MARKER" in before_bytes
    b_generated = (
        app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / generated.json()["path"]
    )
    assert b"B-GENERATE" in b_generated.read_bytes()
    assert generated.json()["separated_from_original"] is True

    assert app.state.vayu.memory.export_all("owner")["preferences"] == before_prefs
    assert app.state.vayu.notes_store.list_notes(account_id="owner") == before_notes
    assert [
        task.task_id for task in app.state.vayu.orchestrator.tasks.values() if task.account_id == "owner"
    ] == before_tasks

    control = client.post(
        "/memory/preferences",
        headers=user_b,
        json={"key": "b-control", "value": "B-CONTROL"},
    )
    assert control.status_code == 200
    assert control.json()["account_id"] == "user_b"
    assert "B-CONTROL" in client.get("/memory/export", headers=user_b).text
    assert "OWNER-MARKER-AX21" not in client.get("/memory/export", headers=user_b).text


def test_ax211_sandbox_note_list_does_not_cross_accounts(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    assert client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True}).status_code == 200

    created = client.post(
        "/commands",
        headers=owner,
        json={"text": "Write note OWNER-SANDBOX-NOTE", "mode": "agent"},
    ).json()
    assert created["status"] == "completed"
    owner_files = list(app.state.vayu.sandbox.workspace_dir.rglob("*.md"))
    assert owner_files
    assert "OWNER-SANDBOX-NOTE" in owner_files[0].read_text(encoding="utf-8")

    listed = client.post(
        "/commands",
        headers=user_b,
        json={"text": "List files", "mode": "ask"},
    ).json()
    assert "OWNER-SANDBOX-NOTE" not in listed.get("summary", "")
    assert owner_files[0].name not in listed.get("summary", "")
    assert list(app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir.rglob("*.md")) == []
    assert "OWNER-SANDBOX-NOTE" in owner_files[0].read_text(encoding="utf-8")


def test_calendar_events_stay_with_the_creating_account(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    assert client.patch("/permissions/calendar.events", headers=owner, json={"granted": True}).status_code == 200
    assert (
        client.patch(
            "/permissions/calendar.events",
            headers=owner,
            json={"granted": True, "account_id": "user_b"},
        ).status_code
        == 200
    )

    drafted = client.post(
        "/commands",
        headers=owner,
        json={"text": "Create event OWNER-CAL-MARKER tomorrow 10:00", "mode": "agent"},
    ).json()
    assert drafted["status"] == "awaiting_confirmation"
    assert app.state.vayu.tools.calendar_events == {}
    created = client.post(
        f"/tasks/{drafted['task_id']}/confirm",
        headers=owner,
        json={
            "approved": True,
            "approval_id": drafted["approval_id"],
            "plan_version": drafted["plan_version"],
            "approval_digest": drafted["approval_digest"],
        },
    ).json()
    assert created["status"] == "completed"
    assert len(app.state.vayu.tools.calendar_events) == 1
    event = next(iter(app.state.vayu.tools.calendar_events.values()))
    assert event["account_id"] == "owner"

    listed_b = client.post(
        "/commands",
        headers=user_b,
        json={"text": "List events", "mode": "ask"},
    ).json()
    assert "OWNER-CAL-MARKER" not in listed_b.get("summary", "")
    owner_diag = client.get("/diagnostics", headers=owner).json()
    b_diag = client.get("/diagnostics", headers=user_b).json()
    assert owner_diag["calendar_event_count"] == 1
    assert b_diag["calendar_event_count"] == 0

    denied_delete = app.state.vayu.tools.delete_calendar_event(
        event["event_id"], account_id="user_b"
    )
    assert denied_delete.success is False
    assert event["event_id"] in app.state.vayu.tools.calendar_events
    assert app.state.vayu.tools.calendar_events[event["event_id"]]["title"].startswith(
        "OWNER-CAL-MARKER"
    )

    listed_owner = client.post(
        "/commands",
        headers=owner,
        json={"text": "List events", "mode": "ask"},
    ).json()
    assert "OWNER-CAL-MARKER" in listed_owner.get("summary", "")

    b_drafted = client.post(
        "/commands",
        headers=user_b,
        json={"text": "Create event B-CAL-CONTROL tomorrow 11:00", "mode": "agent"},
    ).json()
    assert b_drafted["status"] == "awaiting_confirmation"
    b_created = client.post(
        f"/tasks/{b_drafted['task_id']}/confirm",
        headers=user_b,
        json={
            "approved": True,
            "approval_id": b_drafted["approval_id"],
            "plan_version": b_drafted["plan_version"],
            "approval_digest": b_drafted["approval_digest"],
        },
    ).json()
    assert b_created["status"] == "completed"
    listed_b_again = client.post(
        "/commands",
        headers=user_b,
        json={"text": "List events", "mode": "ask"},
    ).json()
    assert "B-CAL-CONTROL" in listed_b_again.get("summary", "")
    assert "OWNER-CAL-MARKER" not in listed_b_again.get("summary", "")
    assert len(app.state.vayu.tools.calendar_events) == 2


def test_ax213_sign_out_drops_late_session_and_hides_old_profile(tmp_path, monkeypatch):
    _app, client = _make_client(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    created = client.post(
        "/commands",
        headers=owner,
        json={"text": "calculate 9 + 1", "mode": "ask"},
    )
    assert created.status_code == 200
    task_id = created.json()["task_id"]
    assert "10" in created.json()["summary"]

    signed_out = client.delete("/pairing", headers=owner)
    assert signed_out.status_code == 200
    assert client.get(f"/tasks/{task_id}", headers=owner).status_code == 401
    assert client.post("/commands", headers=owner, json={"text": "calculate 1 + 1"}).status_code == 401
    late_job = client.post(
        "/desktop/jobs/job_missing/result",
        headers=owner,
        json={"outcome": "completed", "detail": "OWNER-LATE-RESULT", "seen": []},
    )
    assert late_job.status_code == 401

    user_b = _pair(client, USER_B_KEY)
    b_tasks = client.get("/tasks", headers=user_b)
    b_memory = client.get("/memory", headers=user_b)
    b_notifications = client.get("/notifications", headers=user_b)
    assert b_tasks.json() == []
    assert "9 + 1" not in b_tasks.text
    assert "OWNER-LATE-RESULT" not in b_tasks.text + b_memory.text + b_notifications.text

    owner_again = _pair(client, OWNER_KEY)
    history = client.get("/tasks", headers=owner_again)
    assert history.status_code == 200
    assert any(item["task_id"] == task_id for item in history.json())
    assert client.get("/tasks", headers=owner).status_code == 401
