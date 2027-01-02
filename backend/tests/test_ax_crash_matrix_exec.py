"""Crash cuts at intent, target change, and receipt recover without a second write."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
import pytest
from cryptography.fernet import Fernet

OWNER_KEY = "4" * 36
USER_B_KEY = "5" * 36
MARKER = "CrashMatrixMarker"
BACKEND = Path(__file__).resolve().parents[1]


def _port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = int(sock.getsockname()[1])
    sock.close()
    return port


def _launch(data_dir: Path, key: str, stage: str) -> tuple[subprocess.Popen, str]:
    port = _port()
    script = data_dir.parent / f"serve-{port}.py"
    script.write_text(
        "import os\n"
        "import uvicorn\n"
        "from vayu_engine.api.app import create_app\n"
        "from vayu_engine.config import VayuConfig\n"
        "app = create_app(VayuConfig.from_env())\n"
        "uvicorn.run(app, host='127.0.0.1', port=int(os.environ['VAYU_PORT']), log_level='warning')\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["VAYU_PAIRING_KEY"] = OWNER_KEY
    env["VAYU_SECONDARY_KEYS"] = f"user_b:{USER_B_KEY}"
    env["VAYU_ENCRYPTION_KEY"] = key
    env["VAYU_DATA_DIR"] = str(data_dir)
    env["VAYU_PORT"] = str(port)
    env["PYTHONPATH"] = str(BACKEND)
    env.pop("VAYU_CRASH_AFTER_CHECKPOINT", None)
    if stage:
        env["VAYU_CRASH_STAGE"] = stage
    else:
        env.pop("VAYU_CRASH_STAGE", None)
    proc = subprocess.Popen(
        [sys.executable, str(script)],
        cwd=str(BACKEND),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 20
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("worker_exited")
        try:
            if httpx.get(f"{base}/ready", timeout=0.5).status_code == 200:
                return proc, base
        except httpx.HTTPError:
            time.sleep(0.05)
    proc.kill()
    raise RuntimeError("server_did_not_start")


def _pair(base: str, key: str = OWNER_KEY) -> dict[str, str]:
    response = httpx.post(f"{base}/pair", headers={"Authorization": f"Bearer {key}"}, timeout=10)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _notes(data_dir: Path) -> list[Path]:
    return [
        path
        for path in data_dir.rglob("*.md")
        if MARKER in path.read_text(encoding="utf-8")
    ]


@pytest.mark.parametrize("stage", ["intent", "target", "receipt"])
def test_ax241_crash_cut_reconciles_journal_and_target(tmp_path, stage):
    data_dir = tmp_path / stage
    data_dir.mkdir()
    key = Fernet.generate_key().decode("ascii")
    proc, base = _launch(data_dir, key, stage)
    try:
        owner = _pair(base)
        granted = httpx.patch(
            f"{base}/permissions/files.sandbox",
            headers=owner,
            json={"granted": True},
            timeout=10,
        )
        assert granted.status_code == 200, granted.text
        planned = httpx.post(
            f"{base}/commands",
            headers=owner,
            json={"text": f"Write note {MARKER} then List notes", "mode": "plan"},
            timeout=10,
        )
        assert planned.status_code == 200, planned.text
        task_id = planned.json()["task_id"]
        assert planned.json()["plan_version"] == 1
        assert len(planned.json()["steps"]) == 2

        def execute() -> None:
            try:
                httpx.post(
                    f"{base}/tasks/{task_id}/execute",
                    headers=owner,
                    json={"device": "desktop"},
                    timeout=30,
                )
            except httpx.HTTPError:
                return

        worker = threading.Thread(target=execute, daemon=True)
        worker.start()
        marker = data_dir / f"crash_{stage}"
        deadline = time.time() + 15
        while time.time() < deadline and not marker.exists():
            time.sleep(0.05)
        assert marker.read_text(encoding="utf-8") == stage
        assert (data_dir / "state_checkpoint.enc").is_file()
        assert len(_notes(data_dir)) == (0 if stage == "intent" else 1)
    finally:
        proc.kill()
        proc.wait(timeout=10)

    # Reopen the target store independently of the restarted journal.
    assert len(_notes(data_dir)) == (0 if stage == "intent" else 1)

    proc, base = _launch(data_dir, key, "")
    try:
        owner = _pair(base)
        kept = httpx.get(f"{base}/tasks/{task_id}", headers=owner, timeout=10)
        assert kept.status_code == 200, kept.text
        body = kept.json()
        assert body["account_id"] == "owner"
        assert body["plan_version"] == 1
        assert body["status"] == "planned"
        assert body["context_snapshot"]["recovery_cut"] == stage
        assert body["context_snapshot"]["rollback_count"] == 0
        if stage == "intent":
            assert body["context_snapshot"]["recovery_decision"] == "UNSENT"
            assert body["checkpoint_version"] == 1
            assert body["steps"][0]["status"] in {"pending", "planned"}
            assert len(_notes(data_dir)) == 0
        elif stage == "target":
            assert body["context_snapshot"]["recovery_decision"] == "RECOVERED"
            assert body["checkpoint_version"] == 2
            assert body["steps"][0]["status"] == "completed"
            assert body["steps"][1]["status"] in {"pending", "planned"}
            assert len(_notes(data_dir)) == 1
        else:
            assert body["context_snapshot"]["recovery_decision"] == "CONFIRMED"
            assert body["checkpoint_version"] == 2
            assert body["steps"][0]["status"] == "completed"
            assert body["steps"][1]["status"] in {"pending", "planned"}
            assert body["context_snapshot"]["execution_counters"][body["steps"][0]["step_id"]] == 1
            assert len(_notes(data_dir)) == 1
        if stage == "intent":
            resumed = httpx.post(
                f"{base}/tasks/{task_id}/execute",
                headers=owner,
                json={"device": "desktop", "handoff": True},
                timeout=15,
            )
        else:
            resumed = httpx.post(f"{base}/tasks/{task_id}/resume", headers=owner, timeout=15)
        assert resumed.status_code == 200, resumed.text
        finished = resumed.json()
        assert finished["status"] == "completed"
        assert [step["status"] for step in finished["steps"]] == ["completed", "completed"]
        assert len(_notes(data_dir)) == 1
        if stage == "receipt":
            assert finished["context_snapshot"]["execution_counters"][finished["steps"][0]["step_id"]] == 1
        again = httpx.post(f"{base}/tasks/{task_id}/resume", headers=owner, timeout=10)
        assert again.status_code == 200, again.text
        assert len(_notes(data_dir)) == 1
        hidden = httpx.get(
            f"{base}/tasks/{task_id}",
            headers=_pair(base, USER_B_KEY),
            timeout=10,
        )
        assert hidden.status_code == 404
    finally:
        proc.kill()
        proc.wait(timeout=10)
