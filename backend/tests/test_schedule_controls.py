"""Schedule edit, restart, expiry, usage caps and execution mechanism."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_KEY = "U" * 36


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_schedule_controls_restart_caps_and_expiry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    key = Fernet.generate_key().decode("ascii")
    data_dir = tmp_path / "data"
    cfg = VayuConfig(env="development", data_dir=data_dir, encryption_key=key)
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    _pair(owner, OWNER_KEY)
    _pair(user, USER_KEY)

    mechanism = owner.get("/schedule-execution").json()
    assert mechanism["execution_mechanism"] == "explicit_tick"
    assert mechanism["background_scheduler"] is False
    assert mechanism["reliable_while_host_sleeps"] is False
    assert "sleeping free tier" in mechanism["render_free_tier_note"]

    created = owner.post(
        "/schedules",
        json={
            "title": "Daily check",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T09:00:00+00:00",
            "end_at_utc": "2026-12-30T12:00:00+00:00",
        },
    ).json()
    listed = owner.get("/schedules").json()
    assert any(row["schedule_id"] == created["schedule_id"] for row in listed)
    edited = owner.patch(
        f"/schedules/{created['schedule_id']}",
        json={"title": "Edited check", "interval_minutes": 30},
    ).json()
    assert edited["title"] == "Edited check"
    assert edited["interval_minutes"] == 30
    paused = owner.patch(f"/schedules/{created['schedule_id']}", json={"status": "paused"}).json()
    assert paused["status"] == "paused"
    paused_tick = owner.post("/schedules/tick", json={"now_utc": "2026-12-30T09:05:00+00:00"}).json()
    assert all(item["schedule_id"] != created["schedule_id"] for item in paused_tick["fired"])
    owner.patch(f"/schedules/{created['schedule_id']}", json={"status": "active"})
    on_time = owner.post("/schedules/tick", json={"now_utc": "2026-12-30T09:05:00+00:00"}).json()
    first = next(item for item in on_time["fired"] if item["schedule_id"] == created["schedule_id"])
    assert first["missed_slots"] == 0
    assert first["check_result"] == "on_time"
    assert first["task_completed"] is False
    assert first["execution_id"] == f"{created['schedule_id']}:{first['slot']}"

    restarted = TestClient(create_app(cfg))
    _pair(restarted, OWNER_KEY)
    again = restarted.post("/schedules/tick", json={"now_utc": "2026-12-30T09:10:00+00:00"}).json()
    assert all(item["schedule_id"] != created["schedule_id"] for item in again["fired"])
    stored = next(row for row in restarted.get("/schedules").json() if row["schedule_id"] == created["schedule_id"])
    assert stored["last_run_slot"] == first["slot"]

    missed_response = restarted.post(
        "/schedules",
        json={
            "title": "Missed check",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T04:00:00+00:00",
        },
    )
    assert missed_response.status_code == 200, missed_response.text
    missed = missed_response.json()
    catch_up = restarted.post("/schedules/tick", json={"now_utc": "2026-12-30T07:10:00+00:00"}).json()
    missed_fire = next(item for item in catch_up["fired"] if item["schedule_id"] == missed["schedule_id"])
    assert missed_fire["missed_slots"] == 3
    assert missed_fire["check_result"] == "missed"
    assert missed_fire["task_completed"] is False

    restarted.patch(f"/schedules/{missed['schedule_id']}", json={"status": "cancelled"})
    after_cancel = restarted.post("/schedules/tick", json={"now_utc": "2026-12-30T08:05:00+00:00"}).json()
    assert all(item["schedule_id"] != missed["schedule_id"] for item in after_cancel["fired"])

    denied = user.put("/schedule-caps", json={"account_id": "user_b", "provider_call_cap": 1})
    assert denied.status_code == 403
    capped = owner.put("/schedule-caps", json={"account_id": "owner", "provider_call_cap": 1}).json()
    assert capped["provider_call_cap"] == 1
    assert capped["provider_calls_used"] == 0

    external = restarted.post(
        "/schedules",
        json={
            "title": "Provider check",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T10:00:00+00:00",
            "external_action": True,
            "authorized_external": True,
        },
    ).json()
    first_call = restarted.post("/schedules/tick", json={"now_utc": "2026-12-30T10:05:00+00:00"}).json()
    counted = next(item for item in first_call["fired"] if item["schedule_id"] == external["schedule_id"])
    assert counted["provider_call"] == "counted"
    assert counted["external_send"] is False
    second_call = restarted.post("/schedules/tick", json={"now_utc": "2026-12-30T11:05:00+00:00"}).json()
    blocked = next(item for item in second_call["fired"] if item["schedule_id"] == external["schedule_id"])
    assert blocked["provider_call"] == "capped"
    assert blocked["external_send"] is False
    assert restarted.get("/schedule-caps").json()["provider_calls_used"] == 1

    ending = restarted.post(
        "/schedules",
        json={
            "title": "Short provider",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T13:00:00+00:00",
            "end_at_utc": "2026-12-30T13:30:00+00:00",
            "external_action": True,
            "authorized_external": True,
        },
    ).json()
    expired = restarted.post("/schedules/tick", json={"now_utc": "2026-12-30T14:00:00+00:00"}).json()
    assert all(item["schedule_id"] != ending["schedule_id"] for item in expired["fired"])
    ending_row = next(row for row in restarted.get("/schedules").json() if row["schedule_id"] == ending["schedule_id"])
    assert ending_row["status"] == "expired"
    assert restarted.get("/schedule-caps").json()["provider_calls_used"] == 1
