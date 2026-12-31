"""Account-scoped grants, revoke before dispatch, and replay after denial."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_B_KEY = "B" * 36


def _app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    return cfg, create_app(cfg)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_owner_grant_does_not_authorize_another_account(tmp_path, monkeypatch):
    cfg, app = _app(tmp_path, monkeypatch)
    client = TestClient(app)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    assert client.patch(
        "/permissions/files.sandbox", headers=owner, json={"granted": True}
    ).status_code == 200
    denied = client.post(
        "/notes", headers=user_b, json={"title": "Lab", "content": "inherited grant"}
    )
    assert denied.status_code == 403
    assert client.get("/notes", headers=user_b).json() == []
    owner_note = client.post(
        "/notes", headers=owner, json={"title": "Lab", "content": "owner control"}
    )
    assert owner_note.status_code == 200

    restarted = TestClient(create_app(cfg))
    owner2 = _pair(restarted, OWNER_KEY)
    user_b2 = _pair(restarted, USER_B_KEY)
    grants = {row["permission_id"]: row for row in restarted.get("/permissions", headers=owner2).json()}
    assert grants["files.sandbox"]["granted"] is True
    assert grants["files.sandbox"]["scope"] == "storage.sandbox"
    b_grants = {
        row["permission_id"]: row
        for row in restarted.get("/permissions?account_id=user_b", headers=owner2).json()
    }
    assert b_grants["files.sandbox"]["granted"] is False
    assert (
        restarted.post(
            "/notes", headers=user_b2, json={"title": "Lab", "content": "after restart"}
        ).status_code
        == 403
    )
    assert restarted.get("/notes", headers=owner2).json()[0]["content"] == "owner control"


def test_revoke_stops_queued_desktop_job_and_replayed_confirm(tmp_path, monkeypatch):
    _cfg, app = _app(tmp_path, monkeypatch)
    phone = TestClient(app)
    pc = TestClient(app)
    phone.headers.update(_pair(phone, OWNER_KEY))
    pc.headers.update(_pair(pc, OWNER_KEY))
    phone.patch("/permissions/desktop.control", json={"granted": True})
    assert pc.post("/desktop/poll", json={"enabled": True}).json()["job"] is None
    queued = phone.post("/commands", json={"text": "open notepad", "device": "android"}).json()
    assert queued["status"] == "executing"
    assert len(app.state.vayu.tools.desktop._jobs) == 1
    phone.patch("/permissions/desktop.control", json={"granted": False})
    first = pc.post("/desktop/poll", json={"enabled": True}).json()
    second = pc.post("/desktop/poll", json={"enabled": True}).json()
    assert first["job"] is None and first["permitted"] is False
    assert second["job"] is None and second["permitted"] is False
    assert app.state.vayu.tools.desktop._jobs == {}
    ended = phone.get(f"/tasks/{queued['task_id']}").json()
    assert ended["status"] == "failed"
    assert "desktop.control" in ended["summary"]
    assert "not granted" in ended["summary"]

    phone.patch("/permissions/files.sandbox", json={"granted": True})
    written = phone.post("/commands", json={"text": "Write note keepme", "mode": "agent"}).json()
    assert written["status"] == "completed"
    before = sorted(path.name for path in (tmp_path / "data" / "sandbox_workspace").rglob("*.md"))
    plan = phone.post("/commands", json={"text": "Delete file keepme.md", "mode": "agent"}).json()
    assert plan["status"] == "awaiting_confirmation"
    phone.patch("/permissions/files.sandbox", json={"granted": False})
    confirm1 = phone.post(f"/tasks/{plan['task_id']}/confirm", json={"approved": True})
    confirm2 = phone.post(f"/tasks/{plan['task_id']}/confirm", json={"approved": True})
    assert confirm1.status_code == 200
    assert confirm2.status_code == 200
    assert "not granted" in confirm1.json()["summary"]
    assert confirm2.json()["summary"] == confirm1.json()["summary"]
    after = sorted(path.name for path in (tmp_path / "data" / "sandbox_workspace").rglob("*.md"))
    assert after == before
    fresh = phone.post("/notes", json={"title": "Later", "content": "blocked"})
    assert fresh.status_code == 403


def test_move_notepad_without_a_side_asks_and_does_not_dispatch(tmp_path, monkeypatch):
    _cfg, app = _app(tmp_path, monkeypatch)
    client = TestClient(app)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/desktop.control", headers=owner, json={"granted": True})
    task = client.post(
        "/commands", headers=owner, json={"text": "Move Notepad", "mode": "agent"}
    ).json()
    assert "Nothing ran" in task["summary"]
    assert app.state.vayu.tools.desktop._jobs == {}
