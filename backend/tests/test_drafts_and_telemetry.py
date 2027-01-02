"""Draft preservation, retry guidance, reconnect snapshot and telemetry opt-out."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "D" * 36
USER_KEY = "E" * 36
ROOT = Path(__file__).resolve().parents[2]


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_drafts_survive_restart_and_telemetry_stays_opted_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=key)
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    _pair(owner, OWNER_KEY)
    _pair(user, USER_KEY)

    saved = owner.put("/drafts", json={"session_id": "compose_a", "text": "Unsent lab note"}).json()
    assert saved["draft"] == "Unsent lab note"
    assert saved["draft_preserved"] is True
    assert saved["retry"] == "resubmit_draft"
    assert user.get("/drafts/compose_a").json()["draft"] == ""

    planned = owner.post(
        "/commands",
        json={"text": "calculate 2 + 2", "mode": "ask", "session_id": "compose_a"},
    ).json()
    task_id = planned["task_id"]

    events = [
        json.loads(line)
        for line in owner.post(
            "/commands/stream",
            json={"text": "calculate 3 + 3", "mode": "ask", "session_id": "compose_a"},
        ).iter_lines()
        if line
    ]
    assert events[-1]["task"]["summary"] == "3 + 3 = 6"

    telemetry = owner.get("/telemetry").json()
    assert telemetry["enabled"] is False
    assert telemetry["sent"] is False
    assert "No optional telemetry" in telemetry["retention"]
    opted = owner.put("/telemetry", json={"enabled": False}).json()
    assert opted["enabled"] is False
    refused = owner.put("/telemetry", json={"enabled": True})
    assert refused.status_code == 409
    assert refused.json()["detail"] == "telemetry_not_implemented"
    guide = (ROOT / "docs/parallel/telemetry.md").read_text(encoding="utf-8")
    assert "Retention: none" in guide

    restarted = TestClient(create_app(cfg))
    _pair(restarted, OWNER_KEY)
    restored = restarted.get("/drafts/compose_a").json()
    assert restored["draft"] == "Unsent lab note"
    assert restored["draft_preserved"] is True
    snapshot = restarted.get(f"/tasks/{task_id}").json()
    assert snapshot["task_id"] == task_id
    assert snapshot["summary"] == "2 + 2 = 4"
    assert restarted.get("/telemetry").json()["enabled"] is False


def test_stream_disconnect_then_restart_keeps_draft_and_task_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=key)
    app = create_app(cfg)
    owner = TestClient(app)
    _pair(owner, OWNER_KEY)
    owner.put("/drafts", json={"session_id": "compose_b", "text": "Keep this draft"})

    entered = threading.Event()
    closed = threading.Event()
    original = app.state.vayu.orchestrator.submit_command

    def delayed(**kwargs):
        progress = kwargs.get("progress")

        def wrapped(message: str) -> bool:
            ok = True if progress is None else bool(progress(message))
            if message == "Thinking":
                entered.set()
                closed.wait(2)
            return ok

        kwargs["progress"] = wrapped
        return original(**kwargs)

    app.state.vayu.orchestrator.submit_command = delayed
    lines: list[str] = []

    def reader() -> None:
        with owner.stream(
            "POST",
            "/commands/stream",
            json={"text": "calculate 8 + 1", "mode": "ask", "session_id": "compose_b"},
        ) as response:
            for line in response.iter_lines():
                lines.append(line)
                break
        closed.set()

    worker = threading.Thread(target=reader)
    worker.start()
    assert entered.wait(2)
    worker.join(3)
    time.sleep(0.4)
    assert len(lines) == 1
    first = json.loads(lines[0])
    assert first["phase"] == "Thinking"
    assert first["seq"] == 1
    assert first["stream_id"]
    tasks = owner.get("/tasks").json()
    assert tasks[-1]["status"] == "cancelled"
    task_id = tasks[-1]["task_id"]

    restarted = TestClient(create_app(cfg))
    _pair(restarted, OWNER_KEY)
    assert restarted.get("/drafts/compose_b").json()["draft"] == "Keep this draft"
    snapshot = restarted.get(f"/tasks/{task_id}").json()
    assert snapshot["task_id"] == task_id
    assert snapshot["status"] == "cancelled"
