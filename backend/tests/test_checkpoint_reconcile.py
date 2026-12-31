"""Reconcile the current commit, working tree, and saved checkpoint."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "X" * 36
BASE = "caf5fb63cc7f546c77072e76631d86d7ad40d736"


def test_checkpoint_reconcile_records_commit_tree_and_saved_state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    client = TestClient(app)
    client.headers["Authorization"] = (
        "Bearer " + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    planned = client.post("/commands", json={"text": "List events", "mode": "plan"})
    assert planned.status_code == 200
    ready = client.get("/ready").json()
    assert ready["checkpoint_ok"] is True
    head = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert len(head) == 40
    status = subprocess.run(
        ["git", "-C", str(ROOT), "status", "--porcelain"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert status.returncode == 0
    progress = (ROOT / "docs/parallel/intelligence-progress.md").read_text(encoding="utf-8")
    assert BASE in progress
    assert "Rollback: reset cursor/intelligence-backend-3fc5" in progress
    paused = client.post("/owner/pause").json()
    assert paused["checkpoint_id"]
    assert paused["checkpoint_id"] != "none"
