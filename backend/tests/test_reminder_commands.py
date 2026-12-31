"""Reminder commands: typed plan, clarification, execution and account denial."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_B_KEY = "B" * 36


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(
        env="development",
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_reminder_plan_clarify_execute_and_isolation(tmp_path, monkeypatch):
    app, client = _client(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    assert client.patch("/permissions/calendar.events", headers=owner, json={"granted": True}).status_code == 200

    ambiguous = client.post(
        "/commands",
        headers=owner,
        json={"text": "Remind me to study tomorrow at 8", "mode": "agent"},
    ).json()
    assert ambiguous["status"] == "completed"
    assert "AM or PM" in ambiguous["summary"]
    assert client.get("/reminders", headers=owner).json() == []

    planned = client.post(
        "/commands",
        headers=owner,
        json={
            "text": "Create reminder Study at 2032-02-10T09:00 Asia/Kolkata",
            "mode": "plan",
        },
    ).json()
    assert planned["status"] == "planned"
    assert planned["steps"][0]["proposal"]["action_type"] == "create_reminder"
    assert "2032-02-10T09:00" in planned["steps"][0]["proposal"]["summary"]
    assert client.get("/reminders", headers=owner).json() == []

    created = client.post(
        "/commands",
        headers=owner,
        json={
            "text": "Create reminder Study at 2032-02-10T09:00 Asia/Kolkata",
            "mode": "agent",
        },
    ).json()
    assert created["status"] == "completed"
    stored = client.get("/reminders", headers=owner).json()
    assert len(stored) == 1
    assert stored[0]["due_at_utc"] == "2032-02-10T03:30:00+00:00"
    assert stored[0]["status"] == "scheduled"
    reminder_id = stored[0]["reminder_id"]
    assert reminder_id in created["summary"]

    listed = client.post(
        "/commands",
        headers=owner,
        json={"text": "List reminders", "mode": "ask"},
    ).json()
    assert reminder_id in listed["summary"]
    assert "2032-02-10T03:30:00+00:00" in listed["summary"]

    edited = client.post(
        "/commands",
        headers=owner,
        json={"text": f"Change reminder {reminder_id} to 2032-02-10T10:00", "mode": "agent"},
    ).json()
    assert edited["status"] == "completed"
    assert client.get("/reminders", headers=owner).json()[0]["due_at_utc"] == "2032-02-10T04:30:00+00:00"

    foreign = client.post(
        "/commands",
        headers=user_b,
        json={"text": f"Cancel reminder {reminder_id}", "mode": "agent"},
    ).json()
    assert foreign["status"] == "failed"
    assert client.get("/reminders", headers=owner).json()[0]["status"] == "scheduled"
    assert client.get("/reminders", headers=user_b).json() == []

    cancelled = client.post(
        "/commands",
        headers=owner,
        json={"text": f"Cancel reminder {reminder_id}", "mode": "agent"},
    ).json()
    assert cancelled["status"] == "completed"
    assert client.get("/reminders", headers=owner).json()[0]["status"] == "cancelled"
    assert app.state.vayu.orchestrator.reminders[reminder_id]["status"] == "cancelled"
