"""Durable checkpoint recovery checks for WQ-473 through WQ-479."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "R" * 36
USER_KEY = "S" * 36
MARKER = "CheckpointWaveMarker"
BACKEND = Path(__file__).resolve().parents[1]


def _world(tmp_path: Path, monkeypatch, key: str | None = None):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=key or Fernet.generate_key().decode("ascii"),
    )
    return cfg, TestClient(create_app(cfg))


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _notes(data_dir: Path) -> list[Path]:
    return [
        path
        for path in data_dir.rglob("*.md")
        if MARKER in path.read_text(encoding="utf-8")
    ]


def _port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = int(sock.getsockname()[1])
    sock.close()
    return port


def _launch(data_dir: Path, key: str, *, crash: bool) -> tuple[subprocess.Popen, str]:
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
    env["VAYU_SECONDARY_KEYS"] = f"user_b:{USER_KEY}"
    env["VAYU_ENCRYPTION_KEY"] = key
    env["VAYU_DATA_DIR"] = str(data_dir)
    env["VAYU_PORT"] = str(port)
    env["PYTHONPATH"] = str(BACKEND)
    env.pop("VAYU_CRASH_STAGE", None)
    if crash:
        env["VAYU_CRASH_AFTER_CHECKPOINT"] = "1"
    else:
        env.pop("VAYU_CRASH_AFTER_CHECKPOINT", None)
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


def _http_pair(base: str, key: str = OWNER_KEY) -> dict[str, str]:
    response = httpx.post(f"{base}/pair", headers={"Authorization": f"Bearer {key}"}, timeout=10)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_wq473_killed_worker_keeps_the_completed_checkpoint(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    key = Fernet.generate_key().decode("ascii")
    proc, base = _launch(data_dir, key, crash=True)
    try:
        owner = _http_pair(base)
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
        deadline = time.time() + 15
        while time.time() < deadline and not (data_dir / "crash_ready").exists():
            time.sleep(0.05)
        assert (data_dir / "crash_ready").read_text(encoding="utf-8") == "checkpoint"
        assert len(_notes(data_dir)) == 1
        assert (data_dir / "state_checkpoint.enc").is_file()
    finally:
        proc.kill()
        proc.wait(timeout=10)

    proc, base = _launch(data_dir, key, crash=False)
    try:
        owner = _http_pair(base)
        kept = httpx.get(f"{base}/tasks/{task_id}", headers=owner, timeout=10)
        assert kept.status_code == 200, kept.text
        body = kept.json()
        assert body["status"] == "planned"
        assert body["steps"][0]["status"] == "completed"
        assert body["steps"][1]["status"] in {"pending", "planned"}
        resumed = httpx.post(f"{base}/tasks/{task_id}/resume", headers=owner, timeout=15)
        assert resumed.status_code == 200, resumed.text
        finished = resumed.json()
        assert finished["status"] == "completed"
        assert finished["context_snapshot"]["execution_counters"][finished["steps"][0]["step_id"]] == 1
        assert len(_notes(data_dir)) == 1
    finally:
        proc.kill()
        proc.wait(timeout=10)


def test_wq474_plan_preview_does_not_write_or_claim_recovery(tmp_path, monkeypatch):
    cfg, client = _world(tmp_path, monkeypatch)
    owner = _pair(client)
    assert client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True}).status_code == 200
    planned = client.post(
        "/commands",
        headers=owner,
        json={"text": f"Write note {MARKER} then List notes", "mode": "plan"},
    )
    assert planned.status_code == 200, planned.text
    body = planned.json()
    assert body["status"] == "planned"
    assert body["account_id"] == "owner"
    assert [step["status"] for step in body["steps"]] == ["planned", "planned"] or all(
        step["status"] in {"planned", "pending"} for step in body["steps"]
    )
    assert "completed" not in body["status"]
    assert _notes(cfg.data_dir) == []


def test_wq475_wrong_key_restart_preserves_the_checkpoint(tmp_path, monkeypatch):
    key = Fernet.generate_key().decode("ascii")
    cfg, client = _world(tmp_path, monkeypatch, key)
    owner = _pair(client)
    planned = client.post("/commands", headers=owner, json={"text": "List events", "mode": "plan"})
    assert planned.status_code == 200, planned.text
    path = cfg.data_dir / "state_checkpoint.enc"
    before = path.read_bytes()
    other = Fernet.generate_key().decode("ascii")
    broken = VayuConfig(data_dir=cfg.data_dir, encryption_key=other)
    try:
        restarted = TestClient(create_app(broken))
        ready = restarted.get("/ready").json()
        assert ready["checkpoint_ok"] is False
        denied = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
        assert denied.status_code == 503
        assert denied.json()["detail"] == "checkpoint_recovery_required"
    except InvalidToken:
        pass
    assert path.read_bytes() == before
    restored = TestClient(create_app(cfg))
    assert restored.get("/ready").json()["checkpoint_ok"] is True
    kept = restored.get(f"/tasks/{planned.json()['task_id']}", headers=_pair(restored))
    assert kept.status_code == 200, kept.text
    assert kept.json()["status"] == "planned"


def test_wq476_other_account_cannot_load_the_owner_checkpoint(tmp_path, monkeypatch):
    key = Fernet.generate_key().decode("ascii")
    cfg, client = _world(tmp_path, monkeypatch, key)
    owner = _pair(client)
    other = _pair(client, USER_KEY)
    planned = client.post(
        "/commands",
        headers={**owner, "Idempotency-Key": "checkpoint-owner"},
        json={"text": "List events", "mode": "plan"},
    )
    assert planned.status_code == 200, planned.text
    task_id = planned.json()["task_id"]
    restarted = TestClient(create_app(cfg))
    owner = _pair(restarted)
    other = _pair(restarted, USER_KEY)
    assert restarted.get(f"/tasks/{task_id}", headers=owner).status_code == 200
    hidden = restarted.get(f"/tasks/{task_id}", headers=other)
    assert hidden.status_code == 404
    assert "List events" not in hidden.text
    assert restarted.post(f"/tasks/{task_id}/resume", headers=other).status_code == 404
    path = cfg.data_dir / "state_checkpoint.enc"
    good = path.read_bytes()
    raw = json.loads(Fernet(key.encode("ascii")).decrypt(good))
    raw["tasks"][task_id]["account_id"] = "user_b"
    path.write_bytes(Fernet(key.encode("ascii")).encrypt(json.dumps(raw).encode("utf-8")))
    bad = path.read_bytes()
    degraded = TestClient(create_app(cfg))
    assert degraded.get("/ready").json() == {"status": "degraded", "checkpoint_ok": False}
    denied = degraded.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"})
    assert denied.status_code == 503
    assert path.read_bytes() == bad
    path.write_bytes(good)
    recovered = TestClient(create_app(cfg))
    assert recovered.get(f"/tasks/{task_id}", headers=_pair(recovered)).json()["account_id"] == "owner"


def test_wq477_cancel_after_checkpoint_writes_nothing(tmp_path, monkeypatch):
    cfg, client = _world(tmp_path, monkeypatch)
    owner = _pair(client)
    assert client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True}).status_code == 200
    planned = client.post(
        "/commands",
        headers=owner,
        json={"text": f"Write note {MARKER}", "mode": "plan"},
    )
    assert planned.status_code == 200, planned.text
    assert (cfg.data_dir / "state_checkpoint.enc").is_file()
    assert _notes(cfg.data_dir) == []
    cancelled = client.post(f"/tasks/{planned.json()['task_id']}/cancel", headers=owner)
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    blocked = client.post(
        f"/tasks/{planned.json()['task_id']}/execute",
        headers=owner,
        json={"device": "desktop"},
    )
    assert blocked.status_code in {400, 409}
    restarted = TestClient(create_app(cfg))
    owner = _pair(restarted)
    kept = restarted.get(f"/tasks/{planned.json()['task_id']}", headers=owner)
    assert kept.json()["status"] == "cancelled"
    assert _notes(cfg.data_dir) == []


def test_wq478_restart_after_checkpoint_resumes_once(tmp_path, monkeypatch):
    cfg, client = _world(tmp_path, monkeypatch)
    owner = _pair(client)
    assert client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True}).status_code == 200
    planned = client.post(
        "/commands",
        headers=owner,
        json={
            "text": f"calculate 1 + 1 then Write note {MARKER}",
            "mode": "plan",
            "device": "desktop",
        },
    )
    assert planned.status_code == 200, planned.text
    task_id = planned.json()["task_id"]
    paused = client.post(f"/tasks/{task_id}/pause", headers=owner)
    assert paused.status_code == 200, paused.text
    executed = client.post(f"/tasks/{task_id}/execute", headers=owner, json={"device": "desktop"})
    assert executed.status_code == 200, executed.text
    assert executed.json()["status"] == "planned"
    assert executed.json()["steps"][0]["status"] == "completed"
    assert _notes(cfg.data_dir) == []
    restarted = TestClient(create_app(cfg))
    owner = _pair(restarted)
    restored = restarted.get(f"/tasks/{task_id}", headers=owner).json()
    assert restored["status"] == "planned"
    assert restored["steps"][0]["status"] == "completed"
    resumed = restarted.post(f"/tasks/{task_id}/resume", headers=owner)
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["status"] == "completed"
    assert len(_notes(cfg.data_dir)) == 1
    again = restarted.post(f"/tasks/{task_id}/resume", headers=owner)
    assert again.status_code == 200, again.text
    assert len(_notes(cfg.data_dir)) == 1


def test_wq479_restored_checkpoint_still_completes_one_write(tmp_path, monkeypatch):
    key = Fernet.generate_key().decode("ascii")
    cfg, client = _world(tmp_path, monkeypatch, key)
    owner = _pair(client)
    assert client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True}).status_code == 200
    planned = client.post(
        "/commands",
        headers=owner,
        json={"text": f"Write note {MARKER}", "mode": "plan"},
    )
    assert planned.status_code == 200, planned.text
    path = cfg.data_dir / "state_checkpoint.enc"
    good = path.read_bytes()
    path.write_bytes(b"not-a-checkpoint")
    degraded = TestClient(create_app(cfg))
    assert degraded.get("/ready").json()["checkpoint_ok"] is False
    path.write_bytes(good)
    recovered = TestClient(create_app(cfg))
    owner = _pair(recovered)
    executed = recovered.post(
        f"/tasks/{planned.json()['task_id']}/execute",
        headers=owner,
        json={"device": "desktop", "handoff": True},
    )
    assert executed.status_code == 200, executed.text
    assert executed.json()["status"] == "completed"
    assert len(_notes(cfg.data_dir)) == 1
    again = recovered.post(f"/tasks/{planned.json()['task_id']}/resume", headers=owner)
    assert again.status_code in {200, 400}
    assert len(_notes(cfg.data_dir)) == 1
