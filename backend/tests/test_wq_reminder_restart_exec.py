"""Reminder restart, resume, and timezone fault checks for WQ-285 through WQ-287."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "R" * 36
USER_B_KEY = "S" * 36


def _open(cfg: VayuConfig) -> tuple[TestClient, dict[str, str], dict[str, str]]:
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    other = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_B_KEY}"}).json()["token"]
    }
    return client, owner, other


def _cfg(tmp_path: Path, monkeypatch) -> VayuConfig:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    return VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
    )


def test_wq285_cancel_after_restart_stops_the_pending_reminder(tmp_path, monkeypatch):
    cfg = _cfg(tmp_path, monkeypatch)
    client, owner, _other = _open(cfg)
    created = client.post(
        "/reminders",
        headers=owner,
        json={"title": "Before fire", "due_at": "2032-02-10T09:00", "timezone": "Asia/Kolkata"},
    ).json()
    early = client.post(
        "/reminders/tick",
        headers=owner,
        json={"now_utc": "2032-02-10T03:00:00+00:00"},
    ).json()
    assert early["count"] == 0
    restarted, owner, _other = _open(cfg)
    stored = restarted.get("/reminders", headers=owner).json()
    assert len(stored) == 1
    assert stored[0]["reminder_id"] == created["reminder_id"]
    assert stored[0]["status"] == "scheduled"
    assert stored[0].get("delivery_state") == "pending"
    cancelled = restarted.patch(
        f"/reminders/{created['reminder_id']}",
        headers=owner,
        json={"status": "cancelled"},
    ).json()
    assert cancelled["status"] == "cancelled"
    due = restarted.post(
        "/reminders/tick",
        headers=owner,
        json={"now_utc": "2032-02-10T03:30:00+00:00"},
    ).json()
    assert due["count"] == 0
    assert due["delivered"] == []
    later = restarted.get("/reminders", headers=owner).json()[0]
    assert later["status"] == "cancelled"
    assert later.get("delivery_state") != "due"


def test_wq286_restart_before_fire_delivers_the_reminder_once(tmp_path, monkeypatch):
    cfg = _cfg(tmp_path, monkeypatch)
    client, owner, other = _open(cfg)
    created = client.post(
        "/reminders",
        headers=owner,
        json={"title": "Resume once", "due_at": "2032-02-10T09:00", "timezone": "Asia/Kolkata"},
    ).json()
    restarted, owner, other = _open(cfg)
    assert restarted.get("/reminders", headers=other).json() == []
    foreign = restarted.post(
        "/reminders/tick",
        headers=other,
        json={"now_utc": "2032-02-10T03:30:00+00:00"},
    ).json()
    assert foreign["count"] == 0
    due = restarted.post(
        "/reminders/tick",
        headers=owner,
        json={"now_utc": "2032-02-10T03:30:00+00:00"},
    ).json()
    assert due["count"] == 1
    assert due["delivered"][0]["reminder_id"] == created["reminder_id"]
    again, owner, other = _open(cfg)
    second = again.post(
        "/reminders/tick",
        headers=owner,
        json={"now_utc": "2032-02-10T04:00:00+00:00"},
    ).json()
    assert second["count"] == 0
    stored = again.get("/reminders", headers=owner).json()
    assert len(stored) == 1
    assert stored[0]["delivery_state"] == "due"
    assert again.get("/reminders", headers=other).json() == []


def test_wq287_ambiguous_time_is_rejected_and_a_valid_reminder_still_fires(tmp_path, monkeypatch):
    cfg = _cfg(tmp_path, monkeypatch)
    client, owner, _other = _open(cfg)
    ambiguous = client.post(
        "/reminders",
        headers=owner,
        json={"title": "Fold", "due_at": "2026-11-01T01:30", "timezone": "America/New_York"},
    )
    assert ambiguous.status_code == 422
    assert ambiguous.json()["detail"] == "ambiguous_local_time_specify_utc_offset"
    assert client.get("/reminders", headers=owner).json() == []
    created = client.post(
        "/reminders",
        headers=owner,
        json={"title": "Valid", "due_at": "2032-02-10T09:00", "timezone": "Asia/Kolkata"},
    ).json()
    moved = client.patch(
        f"/reminders/{created['reminder_id']}",
        headers=owner,
        json={"timezone": "America/New_York"},
    )
    assert moved.status_code == 422
    assert moved.json()["detail"] == "specify_due_time_for_new_timezone"
    stored = client.get("/reminders", headers=owner).json()[0]
    assert stored["timezone"] == "Asia/Kolkata"
    assert stored["due_at_utc"] == "2032-02-10T03:30:00+00:00"
    due = client.post(
        "/reminders/tick",
        headers=owner,
        json={"now_utc": "2032-02-10T03:30:00+00:00"},
    ).json()
    again = client.post(
        "/reminders/tick",
        headers=owner,
        json={"now_utc": "2032-02-10T04:00:00+00:00"},
    ).json()
    assert due["count"] == 1
    assert again["count"] == 0
