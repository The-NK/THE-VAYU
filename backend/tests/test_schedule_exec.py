"""Conversation export, reminder, and schedule checks for EXEC-246 through EXEC-253."""

from __future__ import annotations

import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
import uvicorn
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "H" * 36
USER_B_KEY = "I" * 36
USER_C_KEY = "J" * 36


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY},user_c:{USER_C_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_exec246_export_contains_only_the_selected_conversation(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, USER_B_KEY)
    other = _pair(client, USER_C_KEY)
    selected = client.post("/conversations", headers=owner, json={"title": "Selected thread"}).json()
    sibling = client.post("/conversations", headers=owner, json={"title": "Sibling thread"}).json()
    client.post(
        f"/conversations/{selected['conversation_id']}/turns",
        headers=owner,
        json={"role": "user", "text": "selected-only marker"},
    )
    client.post(
        f"/conversations/{sibling['conversation_id']}/turns",
        headers=owner,
        json={"role": "user", "text": "sibling-only marker"},
    )
    exported = client.get(
        f"/conversations/{selected['conversation_id']}/export",
        headers=owner,
    )
    assert exported.status_code == 200
    body = exported.json()
    assert body["scope"] == "selected_conversation"
    assert body["conversation_id"] == selected["conversation_id"]
    texts = [turn["text"] for turn in body["turns"]]
    assert texts == ["selected-only marker"]
    assert "sibling-only marker" not in exported.text
    foreign = client.get(
        f"/conversations/{selected['conversation_id']}/export",
        headers=other,
    )
    assert foreign.status_code == 404
    assert "selected-only marker" not in foreign.text


def test_exec247_one_time_reminder_fires_exactly_once(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    created = client.post(
        "/reminders",
        headers=headers,
        json={"title": "Once", "due_at": "2032-02-10T09:00", "timezone": "Asia/Kolkata"},
    ).json()
    before = client.post(
        "/reminders/tick",
        headers=headers,
        json={"now_utc": "2032-02-10T03:00:00+00:00"},
    ).json()
    due = client.post(
        "/reminders/tick",
        headers=headers,
        json={"now_utc": "2032-02-10T03:30:00+00:00"},
    ).json()
    again = client.post(
        "/reminders/tick",
        headers=headers,
        json={"now_utc": "2032-02-10T04:00:00+00:00"},
    ).json()
    assert before["count"] == 0
    assert due["count"] == 1
    assert due["delivered"][0]["reminder_id"] == created["reminder_id"]
    assert again["count"] == 0


def test_exec248_daily_schedule_stops_after_the_end_date(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    created = client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "Daily until end",
            "timezone": "Asia/Kolkata",
            "interval_minutes": 1440,
            "start_at_utc": "2032-02-10T09:00",
            "end_at_utc": "2032-02-12T09:00",
        },
    ).json()
    slots = []
    for now in (
        "2032-02-10T03:30:00+00:00",
        "2032-02-11T03:30:00+00:00",
        "2032-02-12T03:30:00+00:00",
        "2032-02-13T03:30:00+00:00",
    ):
        tick = client.post("/schedules/tick", headers=headers, json={"now_utc": now}).json()
        slots.extend(item["slot"] for item in tick["fired"] if item["schedule_id"] == created["schedule_id"])
    assert slots == [
        "2032-02-10T03:30:00+00:00",
        "2032-02-11T03:30:00+00:00",
        "2032-02-12T03:30:00+00:00",
    ]
    listed = client.get("/schedules", headers=headers).json()
    row = next(item for item in listed if item["schedule_id"] == created["schedule_id"])
    assert row["status"] == "expired"
    assert row["run_count"] == 3


def test_exec249_kolkata_instant_stays_the_same_when_viewed_elsewhere(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    created = client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "Kolkata morning",
            "timezone": "Asia/Kolkata",
            "interval_minutes": 60,
            "start_at_utc": "2032-02-10T09:00",
        },
    ).json()
    assert created["next_run_utc"] == "2032-02-10T03:30:00+00:00"
    assert created["next_run_local"] == "2032-02-10T09:00:00+05:30"
    viewed = client.get(
        "/schedules",
        headers=headers,
        params={"view_timezone": "America/New_York"},
    ).json()
    row = next(item for item in viewed if item["schedule_id"] == created["schedule_id"])
    assert row["next_run_utc"] == "2032-02-10T03:30:00+00:00"
    assert row["viewed_next_run"] == "2032-02-09T22:30:00-05:00"
    assert "stored instant is unchanged" in row["display_note"]


def test_exec250_ambiguous_local_time_requires_an_offset(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    ambiguous = client.post(
        "/reminders",
        headers=headers,
        json={"title": "Fold", "due_at": "2026-11-01T01:30", "timezone": "America/New_York"},
    )
    assert ambiguous.status_code == 422
    assert ambiguous.json()["detail"] == "ambiguous_local_time_specify_utc_offset"
    assert client.get("/reminders", headers=headers).json() == []
    resolved = client.post(
        "/reminders",
        headers=headers,
        json={
            "title": "Fold",
            "due_at": "2026-11-01T01:30:00-04:00",
            "timezone": "America/New_York",
        },
    )
    assert resolved.status_code == 200
    assert resolved.json()["due_at_utc"] == "2026-11-01T05:30:00+00:00"


def test_exec252_cancelled_schedule_emits_no_later_delivery(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    created = client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "Daily cancel",
            "timezone": "UTC",
            "interval_minutes": 1440,
            "start_at_utc": "2032-02-10T09:00:00+00:00",
        },
    ).json()
    first = client.post(
        "/schedules/tick",
        headers=headers,
        json={"now_utc": "2032-02-10T09:00:00+00:00"},
    ).json()
    assert first["count"] == 1
    cancelled = client.patch(
        f"/schedules/{created['schedule_id']}",
        headers=headers,
        json={"status": "cancelled"},
    ).json()
    assert cancelled["status"] == "cancelled"
    later = client.post(
        "/schedules/tick",
        headers=headers,
        json={"now_utc": "2032-02-12T09:00:00+00:00"},
    ).json()
    assert later["count"] == 0
    assert later["fired"] == []


def test_exec253_finished_task_notification_matches_completion(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "calculate 2 + 2", "mode": "plan"},
    ).json()
    assert planned["status"] == "planned"
    assert client.get("/notifications", headers=headers).json() == []
    done = client.post(
        "/commands",
        headers=headers,
        json={"text": "calculate 2 + 2", "mode": "agent"},
    ).json()
    assert done["status"] == "completed"
    stored = client.get(f"/tasks/{done['task_id']}", headers=headers).json()
    assert stored["status"] == "completed"
    notes = client.get("/notifications", headers=headers).json()
    match = [item for item in notes if done["task_id"] in item["message"]]
    assert len(match) == 1
    assert "status completed" in match[0]["message"]
    assert "status failed" not in match[0]["message"]


class _LiveEngine:
    def __init__(self, app):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=self.port, log_level="error")
        )
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.thread.start()
        deadline = time.monotonic() + 10
        while not self.server.started:
            assert self.thread.is_alive()
            assert time.monotonic() < deadline
            time.sleep(0.02)
        self.base = f"http://127.0.0.1:{self.port}"

    def close(self) -> None:
        self.server.should_exit = True
        self.thread.join(10)

    def pair(self, key: str) -> dict[str, str]:
        response = httpx.post(
            f"{self.base}/pair",
            headers={"Authorization": f"Bearer {key}"},
            timeout=10,
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['token']}"}


def test_exec251_concurrent_ticks_emit_one_occurrence(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    )
    engine = _LiveEngine(app)
    try:
        headers = engine.pair(USER_B_KEY)
        created = httpx.post(
            f"{engine.base}/schedules",
            headers=headers,
            json={
                "title": "Once slot",
                "timezone": "UTC",
                "interval_minutes": 60,
                "start_at_utc": "2032-02-10T09:00:00+00:00",
            },
            timeout=10,
        )
        assert created.status_code == 200, created.text

        def tick(_: int):
            return httpx.post(
                f"{engine.base}/schedules/tick",
                headers=headers,
                json={"now_utc": "2032-02-10T09:05:00+00:00"},
                timeout=20,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(tick, range(2)))
        assert all(item.status_code == 200 for item in results)
        fired = sum(item.json()["count"] for item in results)
        assert fired == 1
        listed = httpx.get(f"{engine.base}/schedules", headers=headers, timeout=10).json()
        row = next(item for item in listed if item["schedule_id"] == created.json()["schedule_id"])
        assert row["run_count"] == 1
    finally:
        engine.close()
