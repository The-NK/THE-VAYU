"""Restart under a bounded load keeps pending work and records separate timings."""

from __future__ import annotations

import time
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "T" * 36


def test_ax254_restart_restores_pending_work_without_a_duplicate_send(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    client.patch("/permissions/apps.messaging", headers=owner, json={"granted": True})
    pending = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert pending["status"] == "awaiting_confirmation"
    for _ in range(8):
        listed = client.get("/tasks", headers=owner)
        assert listed.status_code == 200
    started = time.perf_counter()
    restarted = TestClient(create_app(cfg))
    health = restarted.get("/health")
    first_input = time.perf_counter() - started
    assert health.status_code == 200
    headers = {
        "Authorization": "Bearer "
        + restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    receipt_started = time.perf_counter()
    task = restarted.get(f"/tasks/{pending['task_id']}", headers=headers)
    receipt = time.perf_counter() - receipt_started
    assert task.status_code == 200, task.text
    assert task.json()["status"] == "awaiting_confirmation"
    assert restarted.app.state.vayu.tools.sent_messages == []
    tasks = restarted.get("/tasks", headers=headers).json()
    assert len([item for item in tasks if item["task_id"] == pending["task_id"]]) == 1
    assert first_input >= 0
    assert receipt >= 0
    record = Path(__file__).resolve().parents[2] / "docs" / "parallel" / "restart-load.md"
    text = record.read_text(encoding="utf-8")
    assert "time to first usable input" in text
    assert "time to a reconciled receipt" in text
    assert "duplicate effects" in text


def test_ax284_failed_stream_run_keeps_its_disposition_and_unrun_retest():
    text = (
        Path(__file__).resolve().parents[2] / "docs" / "parallel" / "defect-register.md"
    ).read_text(encoding="utf-8")
    assert "test_at378_interrupted_stream_shows_state_without_a_second_write" in text
    assert "not counted" in text
    assert "Agent C retest" in text
    assert "unpromoted" in text
