"""Schedule timezone, dedup, quiet hours and missed-slot recovery."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(
        env="development",
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def test_schedules_keep_local_time_dedup_and_recovery_bounds(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    created = client.post(
        "/schedules",
        json={
            "title": "Standup",
            "timezone": "Asia/Kolkata",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T04:00:00+00:00",
        },
    ).json()
    assert created["timezone"] == "Asia/Kolkata"
    assert created["next_run_local"] == "2026-12-30T09:30:00+05:30"
    ambiguous = client.post(
        "/schedules",
        json={
            "title": "Overlap",
            "timezone": "America/New_York",
            "interval_minutes": 60,
            "start_at_utc": "2030-11-03T01:30",
        },
    )
    assert ambiguous.status_code == 422
    assert ambiguous.json()["detail"] == "ambiguous_local_time_specify_utc_offset"
    first = client.post("/schedules/tick", json={"now_utc": "2026-12-30T04:05:00+00:00"}).json()
    assert first["count"] == 1
    execution_id = first["fired"][0]["execution_id"]
    assert execution_id == f"{created['schedule_id']}:{first['fired'][0]['slot']}"
    assert first["fired"][0]["task_completed"] is False
    assert first["fired"][0]["delivery"] == "due"
    second = client.post("/schedules/tick", json={"now_utc": "2026-12-30T04:10:00+00:00"}).json()
    assert second["count"] == 0
    client.patch(f"/schedules/{created['schedule_id']}", json={"status": "cancelled"})
    after_cancel = client.post("/schedules/tick", json={"now_utc": "2026-12-30T05:05:00+00:00"}).json()
    assert after_cancel["count"] == 0

    missed = client.post(
        "/schedules",
        json={
            "title": "Catch up",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T04:00:00+00:00",
        },
    ).json()
    catch_up = client.post("/schedules/tick", json={"now_utc": "2026-12-30T07:10:00+00:00"}).json()
    assert catch_up["count"] == 1
    assert catch_up["fired"][0]["schedule_id"] == missed["schedule_id"]
    assert catch_up["fired"][0]["missed_slots"] == 3
    assert catch_up["fired"][0]["recovery_policy"] == "one_catch_up"
    assert catch_up["fired"][0]["next_run_utc"] == "2026-12-30T08:00:00+00:00"
    repeat = client.post("/schedules/tick", json={"now_utc": "2026-12-30T07:20:00+00:00"}).json()
    assert repeat["count"] == 0

    ending = client.post(
        "/schedules",
        json={
            "title": "Until noon",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T10:00:00+00:00",
            "end_at_utc": "2026-12-30T10:30:00+00:00",
        },
    ).json()
    client.post(f"/schedules/{ending['schedule_id']}/condition")
    stopped = client.post("/schedules/tick", json={"now_utc": "2026-12-30T10:05:00+00:00"}).json()
    assert all(item["schedule_id"] != ending["schedule_id"] for item in stopped["fired"])
    listed = {row["schedule_id"]: row for row in client.get("/schedules").json()}
    assert listed[ending["schedule_id"]]["status"] == "expired"

    client.put(
        "/schedule-preferences",
        json={"quiet_start": "22:00", "quiet_end": "07:00", "timezone": "UTC"},
    )
    private = client.post(
        "/schedules",
        json={
            "title": "Secret title",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T23:00:00+00:00",
            "private": True,
        },
    ).json()
    quiet = client.post("/schedules/tick", json={"now_utc": "2026-12-30T23:05:00+00:00"}).json()
    quiet_fire = next(item for item in quiet["fired"] if item["schedule_id"] == private["schedule_id"])
    assert quiet_fire["delivery"] == "suppressed_quiet_hours"
    assert quiet_fire["notification_message"] == "Private reminder"
    assert "Secret title" not in quiet_fire["notification_message"]

    refused = client.post(
        "/schedules",
        json={
            "title": "Send mail",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-31T01:00:00+00:00",
            "external_action": True,
        },
    )
    assert refused.status_code == 403
    allowed = client.post(
        "/schedules",
        json={
            "title": "Send mail",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-31T01:00:00+00:00",
            "external_action": True,
            "authorized_external": True,
        },
    ).json()
    sent = client.post("/schedules/tick", json={"now_utc": "2026-12-31T01:05:00+00:00"}).json()
    external = next(item for item in sent["fired"] if item["schedule_id"] == allowed["schedule_id"])
    assert external["external_action"] is True
    assert external["external_send"] is False

    client.put(
        "/schedule-preferences",
        json={"quiet_start": None, "quiet_end": None, "timezone": "UTC"},
    )
    reminder = client.post(
        "/reminders",
        json={
            "title": "Call",
            "due_at": "2032-02-10T09:00",
            "timezone": "Asia/Kolkata",
            "private": False,
        },
    ).json()
    assert reminder["due_at_local"] == "2032-02-10T09:00:00+05:30"
    assert reminder["delivery"] == "durable_in_app"
    assert reminder["task_completed"] is False
    due = client.post("/reminders/tick", json={"now_utc": "2032-02-10T03:30:00+00:00"}).json()
    assert due["count"] == 1
    assert due["delivered"][0]["delivery_state"] == "due"
    assert due["delivered"][0]["task_completed"] is False
    completed = client.patch(
        f"/reminders/{reminder['reminder_id']}", json={"status": "completed"}
    ).json()
    assert completed["status"] == "completed"
    assert completed["task_completed"] is True
    assert completed["delivery_state"] == "due"
    cancelled = client.post(
        "/reminders",
        json={"title": "Later", "due_at": "2032-02-11T09:00", "timezone": "UTC"},
    ).json()
    client.patch(f"/reminders/{cancelled['reminder_id']}", json={"status": "cancelled"})
    skipped = client.post("/reminders/tick", json={"now_utc": "2032-02-11T09:05:00+00:00"}).json()
    assert all(item["reminder_id"] != cancelled["reminder_id"] for item in skipped["delivered"])
