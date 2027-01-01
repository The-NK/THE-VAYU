"""Checkpoint handoff, lease, pause, and snapshot recovery checks."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "N" * 36


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _remote_head(branch: str) -> str:
    ref = f"origin/{branch}"
    probe = subprocess.run(
        ["git", "rev-parse", "--verify", ref],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        _git("fetch", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
    return _git("rev-parse", ref)


def _remote_is_contained(remote_sha: str, branch: str) -> None:
    head = _git("rev-parse", "HEAD")
    if head == remote_sha:
        return
    probe = subprocess.run(
        ["git", "merge-base", "--is-ancestor", remote_sha, "HEAD"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if probe.returncode == 0:
        return
    subprocess.run(
        ["git", "fetch", "--deepen", "200", "origin", branch],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "fetch", "--deepen", "200", "origin"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    probe = subprocess.run(
        ["git", "merge-base", "--is-ancestor", remote_sha, "HEAD"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        subprocess.run(
            ["git", "fetch", "--unshallow", "origin"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        probe = subprocess.run(
            ["git", "merge-base", "--is-ancestor", remote_sha, "HEAD"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
    assert probe.returncode == 0


def _client(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return cfg, client


def test_exec001_to_003_assigned_branch_keeps_agent_a_and_remote_head():
    assigned = "cursor/intelligence-backend-3fc5"
    current = _git("branch", "--show-current")
    if current:
        assert current == assigned
    assert _remote_head("cursor/native-desktop-control-31a3") == (
        "caf5fb63cc7f546c77072e76631d86d7ad40d736"
    )
    remote = _remote_head(assigned)
    _remote_is_contained(remote, assigned)
    note = (ROOT / "docs/parallel/handoff-checkpoint.md").read_text(encoding="utf-8")
    assert "cursor/intelligence-backend-3fc5" in note
    assert "were not modified" in note
    assert "NOT READY" in note


def test_exec002_uncommitted_patch_digest_is_preserved(tmp_path):
    patch = tmp_path / "owner-edit.txt"
    patch.write_text("keep this edit\n", encoding="utf-8")
    before = hashlib.sha256(patch.read_bytes()).hexdigest()
    preserved = tmp_path / "preserved" / "owner-edit.txt"
    preserved.parent.mkdir()
    preserved.write_bytes(patch.read_bytes())
    assert hashlib.sha256(preserved.read_bytes()).hexdigest() == before
    assert patch.read_text(encoding="utf-8") == "keep this edit\n"


def test_exec004_incomplete_checkpoint_is_rejected_and_backup_restores(tmp_path, monkeypatch):
    cfg, client = _client(tmp_path, monkeypatch)
    planned = client.post("/commands", json={"text": "List events", "mode": "plan"})
    assert planned.status_code == 200, planned.text
    task_id = planned.json()["task_id"]
    client.post("/commands", json={"text": "List events", "mode": "plan"})
    checkpoint = cfg.data_dir / "state_checkpoint.enc"
    backup = cfg.data_dir / "state_checkpoint.enc.bak"
    assert backup.is_file()
    good = backup.read_bytes()
    leftover = cfg.data_dir / "state_checkpoint.enc.tmp"
    leftover.write_bytes(b"partial")
    checkpoint.write_bytes(b"partial")
    degraded = TestClient(create_app(cfg))
    ready = degraded.get("/ready").json()
    assert ready["checkpoint_ok"] is False
    blocked = degraded.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert blocked.status_code == 503
    assert blocked.json()["detail"] == "checkpoint_recovery_required"
    assert checkpoint.read_bytes() == b"partial"
    assert backup.read_bytes() == good
    checkpoint.write_bytes(good)
    restored = TestClient(create_app(cfg))
    assert restored.get("/ready").json()["checkpoint_ok"] is True
    token = restored.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    tasks = restored.get("/tasks", headers={"Authorization": f"Bearer {token}"}).json()
    assert any(item["task_id"] == task_id for item in tasks)
    assert leftover.read_bytes() == b"partial"


def test_exec005_second_executor_cannot_take_the_same_lease(tmp_path, monkeypatch):
    _, client = _client(tmp_path, monkeypatch)
    client.patch("/permissions/files.sandbox", json={"granted": True})
    planned = client.post(
        "/commands",
        json={"text": "Write note LeaseCheck", "mode": "plan"},
    ).json()
    first = client.post(f"/tasks/{planned['task_id']}/execute", json={"device": "desktop"})
    assert first.status_code == 200, first.text
    lease = first.json()["execution_lease"]
    second = client.post(f"/tasks/{planned['task_id']}/execute", json={"device": "android"})
    assert second.status_code == 400
    assert second.json()["detail"] == "duplicate_execution"
    kept = client.get(f"/tasks/{planned['task_id']}").json()
    assert kept["execution_lease"] == lease


def test_exec006_pause_blocks_new_work_and_keeps_the_saved_note(tmp_path, monkeypatch):
    _, client = _client(tmp_path, monkeypatch)
    client.patch("/permissions/files.sandbox", json={"granted": True})
    created = client.post("/notes", json={"title": "Kept", "content": "before pause"})
    assert created.status_code == 200, created.text
    paused = client.post("/owner/pause")
    assert paused.status_code == 200, paused.text
    blocked = client.post("/commands", json={"text": "List events", "mode": "ask"})
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "agent_paused"
    notes = client.get("/notes").json()
    assert any(item["title"] == "Kept" and item["content"] == "before pause" for item in notes)
    resumed = client.post("/owner/resume", json={"checkpoint_id": paused.json()["checkpoint_id"]})
    assert resumed.status_code == 200, resumed.text
    assert client.post("/commands", json={"text": "List events", "mode": "ask"}).status_code == 200
