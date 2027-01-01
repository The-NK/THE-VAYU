"""Stream reconnect, handoff restore, revoked Android pairing, and secret isolation."""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "H" * 36
USER_B_KEY = "I" * 36
ROOT = Path(__file__).resolve().parents[2]


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_at378_reconnect_replays_only_unseen_stream_events(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    other = _pair(client, USER_B_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    streamed = client.post(
        "/commands/stream",
        headers=owner,
        json={"text": "Write note stream-resume", "mode": "agent"},
    )
    assert streamed.status_code == 200
    events = [json.loads(line) for line in streamed.text.splitlines() if line]
    assert events[0]["phase"] == "Thinking"
    assert events[-1]["task"]["status"] == "completed"
    stream_id = events[0]["stream_id"]
    assert all(item["stream_id"] == stream_id for item in events)
    assert [item["seq"] for item in events] == list(range(1, len(events) + 1))

    resumed = client.get(f"/commands/streams/{stream_id}", headers=owner, params={"after_seq": 1})
    assert resumed.status_code == 200
    replay = [json.loads(line) for line in resumed.text.splitlines() if line]
    assert replay
    assert all(item["seq"] > 1 for item in replay)
    assert replay[-1]["task"]["status"] == "completed"
    assert replay[-1]["task"]["task_id"] == events[-1]["task"]["task_id"]
    assert [item["seq"] for item in replay] == [item["seq"] for item in events if item["seq"] > 1]

    empty = client.get(
        f"/commands/streams/{stream_id}",
        headers=owner,
        params={"after_seq": events[-1]["seq"]},
    )
    assert empty.status_code == 200
    assert empty.text == ""
    foreign = client.get(f"/commands/streams/{stream_id}", headers=other)
    assert foreign.status_code == 404
    notes = list(cfg.data_dir.rglob("*.md"))
    assert len(notes) == 1


def test_at378_interrupted_stream_shows_state_without_a_second_write(tmp_path, monkeypatch):
    cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    original = app.state.vayu.orchestrator.submit_command
    entered = threading.Event()
    closed = threading.Event()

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
        with client.stream(
            "POST",
            "/commands/stream",
            headers=owner,
            json={"text": "Write note interrupted-stream", "mode": "agent"},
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
    assert lines
    first = json.loads(lines[0])
    stream_id = first["stream_id"]
    resumed = client.get(f"/commands/streams/{stream_id}", headers=owner, params={"after_seq": 1})
    assert resumed.status_code == 200
    replay = [json.loads(line) for line in resumed.text.splitlines() if line]
    assert replay
    assert replay[-1]["state"] in {"cancelled", "interrupted"}
    assert list(cfg.data_dir.rglob("*.md")) == []
    again = client.get(f"/commands/streams/{stream_id}", headers=owner, params={"after_seq": 1})
    assert again.text == resumed.text


def test_at312_restart_restores_completed_tasks_without_repeating(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    first = client.post(
        "/commands",
        headers={**owner, "Idempotency-Key": "handoff-note"},
        json={"text": "Write note handoff-once", "mode": "agent"},
    )
    assert first.status_code == 200
    task_id = first.json()["task_id"]
    assert first.json()["status"] == "completed"
    before = list(cfg.data_dir.rglob("*.md"))
    assert len(before) == 1

    restarted = TestClient(create_app(cfg))
    restored_headers = _pair(restarted, OWNER_KEY)
    restored = restarted.get(f"/tasks/{task_id}", headers=restored_headers)
    assert restored.status_code == 200
    assert restored.json()["status"] == "completed"
    replay = restarted.post(
        "/commands",
        headers={**restored_headers, "Idempotency-Key": "handoff-note"},
        json={"text": "Write note handoff-once", "mode": "agent"},
    )
    assert replay.status_code == 200
    assert replay.json()["task_id"] == task_id
    assert len(list(cfg.data_dir.rglob("*.md"))) == 1
    ledger = restarted.get("/tasks", headers=restored_headers).json()
    assert sum(1 for item in ledger if item["task_id"] == task_id) == 1


def test_at324_revoked_android_pairing_is_denied(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    desktop = TestClient(client.app)
    desktop.headers.update(_pair(desktop, OWNER_KEY))
    challenge = desktop.post("/pairing/challenge", json={"ttl_seconds": 30}).json()
    phone = TestClient(client.app)
    redeemed = phone.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "Vayu Android",
            "platform": "android",
        },
    )
    assert redeemed.status_code == 200
    phone.headers["Authorization"] = f"Bearer {redeemed.json()['token']}"
    device_id = redeemed.json()["device_id"]
    listed = desktop.get("/devices").json()
    android = next(item for item in listed if item["device_id"] == device_id)
    assert android["platform"] == "android"
    assert phone.get("/session/me").status_code == 200
    revoked = desktop.delete(f"/devices/{device_id}")
    assert revoked.status_code == 200
    assert phone.get("/session/me").status_code == 401
    assert phone.get("/notes").status_code == 401
    assert desktop.get("/session/me").status_code == 200


def test_r13609_separate_data_dirs_keep_credentials_apart(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    first_cfg = VayuConfig(
        data_dir=tmp_path / "alpha",
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    second_cfg = VayuConfig(
        data_dir=tmp_path / "beta",
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    first = TestClient(create_app(first_cfg))
    second = TestClient(create_app(second_cfg))
    first_headers = _pair(first, OWNER_KEY)
    second_headers = _pair(second, OWNER_KEY)
    added = first.post(
        "/owner/credentials",
        headers=first_headers,
        json={"provider": "gemini", "secret_value": "sk-alpha-only-secret", "label": "alpha-vault"},
    )
    assert added.status_code == 200, added.text
    listed_first = first.get("/owner/credentials", headers=first_headers).json()
    listed_second = second.get("/owner/credentials", headers=second_headers).json()
    assert listed_first["items"]
    assert listed_second["items"] == []
    blob = json.dumps(listed_second) + second.get("/owner/audit", headers=second_headers).text
    assert "sk-alpha-only-secret" not in blob
    assert "alpha-vault" not in json.dumps(listed_second)


def test_r5802_catalog_marks_unverified_cloud_capabilities(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    catalog = {row["model_id"]: row for row in client.get("/owner/catalog", headers=owner).json()}
    local = catalog["vayu-local-rules-v1"]
    assert local["capabilities"] == ["text", "planning", "tools", "offline"]
    assert local["supports_vision"] is False
    assert local["supports_tools"] is True
    assert local["max_context_tokens"] == 16384
    assert local["capability_verification"] == "local_rules"
    assert local["metadata_source"] == "local_runtime"
    cloud = catalog["gpt-4o-mini"]
    assert "vision" in cloud["capabilities"]
    assert cloud["capability_verification"] == "unverified"
    assert cloud["supports_vision"] is True
    visible = client.get("/models", headers=owner).json()
    assert [row["model_id"] for row in visible] == ["vayu-local-rules-v1"]
    assert visible[0]["capability_verification"] == "local_rules"


def test_at093_synthetic_secret_stays_out_of_tracked_files_and_exports(tmp_path, monkeypatch):
    synthetic = "vayu-scan-" + os.urandom(12).hex()
    monkeypatch.setenv("VAYU_SYNTHETIC_SCAN_SECRET", synthetic)
    _cfg, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    written = client.post(
        "/commands",
        headers=owner,
        json={"text": "Write note scan-target", "mode": "agent"},
    )
    assert written.status_code == 200
    exported = client.get("/owner/audit", headers=owner)
    assert exported.status_code == 200
    memory = client.get("/memory/export", headers=owner)
    assert memory.status_code == 200
    haystacks = [
        exported.text,
        memory.text,
        written.text,
        client.get("/health").text,
    ]
    tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    hits = []
    for relative in tracked:
        path = ROOT / relative
        if not path.is_file() or path.suffix.lower() in {".png", ".jpg", ".ico", ".woff", ".woff2"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if synthetic in text:
            hits.append(relative)
    for blob in haystacks:
        assert synthetic not in blob
    assert hits == []
    assert os.environ["VAYU_SYNTHETIC_SCAN_SECRET"] == synthetic
    report = {
        "secret_present_in_environment": True,
        "tracked_hits": hits,
        "export_hits": 0,
        "redacted": True,
    }
    assert synthetic not in json.dumps(report)
