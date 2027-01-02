"""Note summaries, drafts, reminders and sends stay scoped and unsent."""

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
def clients(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    owner = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user = TestClient(app)
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    owner.patch("/permissions/calendar.events", json={"granted": True})
    owner.patch("/permissions/apps.messaging", json={"granted": True})
    owner.patch("/permissions/files.sandbox", json={"granted": True})
    owner.patch("/permissions/files.sandbox", json={"granted": True, "account_id": "user_b"})
    return owner, user


def test_summary_and_drafts_stay_on_authorized_content(clients):
    owner, user = clients
    owner.post("/notes", json={"title": "Lab", "content": "Sample 7 used 12 mL"})
    owner.post("/notes", json={"title": "Budget", "content": "unrelated private total 44"})
    user.post("/notes", json={"title": "Lab", "content": "other account secret 99"})
    summary = owner.post(
        "/commands",
        json={"text": "Summarize note Lab", "mode": "ask"},
    ).json()
    assert summary["status"] == "completed"
    assert "12 mL" in summary["summary"]
    assert "secret 99" not in summary["summary"]
    assert "private total 44" not in summary["summary"]
    assert summary["steps"][0]["proposal"]["action_type"] == "summarize_personal_note"
    assert summary["stages"][0]["effect"] == "read_only"

    draft = owner.post(
        "/commands",
        json={"text": "Draft calendar entry Lab review tomorrow 10:00", "mode": "plan"},
    ).json()
    assert draft["status"] == "planned"
    assert draft["steps"][0]["proposal"]["parameters"] == {
        "title": "Lab review",
        "when": "tomorrow 10:00",
    }
    assert draft["stages"][0]["effect"] == "draft"
    listed = owner.post("/commands", json={"text": "List events", "mode": "agent"}).json()
    assert "Lab review" not in listed["summary"]

    message = owner.post(
        "/commands",
        json={"text": "Draft message to Ada saying the sample is ready", "mode": "agent"},
    ).json()
    assert message["status"] == "completed"
    assert "Nothing was sent" in message["summary"]
    assert message["steps"][0]["proposal"]["parameters"]["recipient"] == "Ada"
    assert message["steps"][0]["proposal"]["parameters"]["body"] == "the sample is ready"


def test_send_reminder_and_cancel_do_not_claim_external_delivery(clients):
    owner, _user = clients
    owner.patch("/permissions/apps.messaging", json={"granted": False})
    denied = owner.post(
        "/commands",
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert denied["status"] != "completed"
    assert "delivered" not in (denied.get("summary") or "").lower()
    owner.patch("/permissions/apps.messaging", json={"granted": True})

    send = owner.post(
        "/commands",
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert send["status"] == "awaiting_confirmation"
    assert "delivered" not in send["summary"].lower()
    confirmed = owner.post(
        f"/tasks/{send['task_id']}/confirm",
        json={
            "approved": True,
            "approval_id": send["approval_id"],
            "approval_digest": send["approval_digest"],
            "plan_version": send["plan_version"],
        },
    ).json()
    assert "Nothing sent" in confirmed["summary"] or "Nothing sent" in (
        confirmed["steps"][0].get("result_summary") or ""
    )
    assert "delivered" not in confirmed["summary"].lower()
    assert confirmed["status"] != "completed" or "Nothing sent" in confirmed["summary"]

    created = owner.post(
        "/commands",
        json={
            "text": "Create reminder Lab review at 2032-02-10T09:00 Asia/Kolkata",
            "mode": "agent",
        },
    ).json()
    assert created["status"] == "completed"
    reminders = owner.get("/reminders").json()
    reminder = next(item for item in reminders if item["title"] == "Lab review")
    assert reminder["timezone"] == "Asia/Kolkata"
    assert reminder["delivery"] == "durable_in_app"
    assert reminder.get("external_send") in (None, False)

    again = owner.post(
        "/reminders",
        json={
            "title": "Lab review",
            "due_at": "2032-02-10T09:00",
            "timezone": "Asia/Kolkata",
            "idempotency_key": "lab-review-1",
        },
    ).json()
    replay = owner.post(
        "/reminders",
        json={
            "title": "Lab review",
            "due_at": "2032-02-10T09:00",
            "timezone": "Asia/Kolkata",
            "idempotency_key": "lab-review-1",
        },
    ).json()
    assert replay["reminder_id"] == again["reminder_id"]
    edited = owner.post(
        "/commands",
        json={
            "text": f"Change reminder {reminder['reminder_id']} to 2032-02-10T10:00",
            "mode": "agent",
        },
    ).json()
    assert edited["status"] == "completed"
    updated = next(
        item for item in owner.get("/reminders").json() if item["reminder_id"] == reminder["reminder_id"]
    )
    assert updated["due_at_input"].startswith("2032-02-10T10:00")
    cancelled = owner.patch(
        f"/reminders/{again['reminder_id']}",
        json={"status": "cancelled"},
    ).json()
    assert cancelled["status"] == "cancelled"
    due = owner.post("/reminders/tick", json={"now_utc": "2032-02-10T03:30:00+00:00"}).json()
    assert all(item["reminder_id"] != again["reminder_id"] for item in due["delivered"])

    replay_command = {
        "text": "Create reminder Lab review at 2032-02-10T09:00 Asia/Kolkata",
        "mode": "agent",
    }
    owner.post("/commands", json=replay_command)
    owner.post("/commands", json=replay_command)
    matching = [
        item
        for item in owner.get("/reminders").json()
        if item["title"] == "Lab review"
        and item["status"] != "cancelled"
        and str(item.get("due_at_input") or "").startswith("2032-02-10T09:00")
    ]
    assert len(matching) == 1
