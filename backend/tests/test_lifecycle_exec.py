"""Stream state, cursor replay, cancel, restart, isolation, and artifact read-back."""

from __future__ import annotations

import json
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "G" * 36
USER_B_KEY = "H" * 36


def _world(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_B_KEY}"}).json()["token"]
    )
    owner.patch("/permissions/files.sandbox", json={"granted": True})
    user.patch("/permissions/files.sandbox", json={"granted": True})
    return cfg, app, owner, user


def _events(response) -> list[dict]:
    return [json.loads(line) for line in response.text.splitlines() if line]


def test_exec061_unfinished_stream_events_are_marked_streaming(tmp_path, monkeypatch):
    _cfg, _app, owner, _user = _world(tmp_path, monkeypatch)
    events = _events(owner.post("/commands/stream", json={"text": "Write note stream-mark", "mode": "agent"}))
    assert events[0]["streaming"] is True
    assert events[0]["complete"] is False
    assert events[-1]["streaming"] is False
    assert events[-1]["complete"] is True
    assert events[-1]["task"]["status"] == "completed"


def test_exec062_reconnect_replays_later_events_once(tmp_path, monkeypatch):
    _cfg, _app, owner, _user = _world(tmp_path, monkeypatch)
    events = _events(owner.post("/commands/stream", json={"text": "Write note cursor-five", "mode": "agent"}))
    assert len(events) >= 2
    stream_id = events[0]["stream_id"]
    cursor = 1
    replay = _events(owner.get(f"/commands/streams/{stream_id}", params={"after_seq": cursor}))
    assert [item["seq"] for item in replay] == [item["seq"] for item in events if item["seq"] > cursor]
    assert len({item["seq"] for item in replay}) == len(replay)
    again = _events(owner.get(f"/commands/streams/{stream_id}", params={"after_seq": cursor}))
    assert [item["seq"] for item in again] == [item["seq"] for item in replay]


def test_exec063_cancel_before_write_starts_no_later_stage(tmp_path, monkeypatch):
    cfg, _app, owner, _user = _world(tmp_path, monkeypatch)
    planned = owner.post("/commands", json={"text": "Write note cancel-stage", "mode": "plan"}).json()
    cancelled = owner.post(f"/tasks/{planned['task_id']}/cancel").json()
    assert cancelled["status"] == "cancelled"
    executed = owner.post(f"/tasks/{planned['task_id']}/execute")
    assert executed.status_code in {200, 409, 422}
    if executed.status_code == 200:
        assert executed.json()["status"] in {"cancelled", "blocked", "failed"}
    stored = owner.get(f"/tasks/{planned['task_id']}").json()
    assert stored["status"] == "cancelled"
    assert list(cfg.data_dir.rglob("*cancel-stage*")) == []


def test_exec064_restart_keeps_checkpoint_without_false_success(tmp_path, monkeypatch):
    cfg, _app, owner, _user = _world(tmp_path, monkeypatch)
    planned = owner.post("/commands", json={"text": "List events", "mode": "plan"}).json()
    checkpoint = cfg.data_dir / "state_checkpoint.enc"
    backup = cfg.data_dir / "state_checkpoint.enc.bak"
    assert checkpoint.is_file()
    good = backup.read_bytes() if backup.is_file() else checkpoint.read_bytes()
    checkpoint.write_bytes(b"partial")
    restarted = TestClient(create_app(cfg))
    ready = restarted.get("/ready").json()
    assert ready["checkpoint_ok"] is False
    blocked = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert blocked.status_code == 503
    checkpoint.write_bytes(good)
    restored = TestClient(create_app(cfg))
    token = restored.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    tasks = restored.get("/tasks", headers={"Authorization": f"Bearer {token}"}).json()
    match = next(item for item in tasks if item["task_id"] == planned["task_id"])
    assert match["status"] != "completed" or planned["status"] == "completed"


def test_exec065_parallel_streams_stay_on_their_accounts(tmp_path, monkeypatch):
    _cfg, _app, owner, user = _world(tmp_path, monkeypatch)
    owner_events = _events(owner.post("/commands/stream", json={"text": "Write note owner-stream", "mode": "agent"}))
    user_events = _events(user.post("/commands/stream", json={"text": "Write note user-stream", "mode": "agent"}))
    assert owner_events[-1]["task"]["account_id"] == "owner"
    assert user_events[-1]["task"]["account_id"] == "user_b"
    hidden = user.get(f"/commands/streams/{owner_events[0]['stream_id']}")
    assert hidden.status_code == 404
    assert "owner-stream" not in hidden.text
    assert owner_events[0]["stream_id"] != user_events[0]["stream_id"]


def test_exec066_missing_artifact_is_marked_incomplete(tmp_path, monkeypatch):
    cfg, _app, owner, _user = _world(tmp_path, monkeypatch)
    created = owner.post(
        "/artifacts/generate",
        json={"relative_path": "proof.md", "title": "Proof", "content": "kept", "format": "md"},
    )
    assert created.status_code == 200, created.text
    present = owner.post(
        "/artifacts/verify",
        json={"relative_path": "proof.md", "title": "Proof", "content": "kept", "format": "md"},
    ).json()
    assert present["verified"] is True
    matches = list(Path(cfg.data_dir).rglob("proof.md"))
    assert matches
    matches[0].unlink()
    missing = owner.post(
        "/artifacts/verify",
        json={"relative_path": "proof.md", "title": "Proof", "content": "kept", "format": "md"},
    ).json()
    assert missing["verified"] is False
    assert missing["status"] == "incomplete"
    assert missing["reason"] == "artifact_missing"
