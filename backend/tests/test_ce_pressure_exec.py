"""Bounded synthetic tasks, per-account capacity, and queue fairness."""

from __future__ import annotations

import socket
import threading
import time
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import httpx
import uvicorn
from cryptography.fernet import Fernet

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "7" * 36
USER_B_KEY = "8" * 36


def _port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = int(sock.getsockname()[1])
    sock.close()
    return port


def _serve(tmp_path: Path, monkeypatch, **cfg_kw):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        **cfg_kw,
    )
    app = create_app(cfg)
    port = _port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            if httpx.get(f"{base}/ready", timeout=0.5).status_code == 200:
                return cfg, base, server, thread
        except httpx.HTTPError:
            time.sleep(0.05)
    server.should_exit = True
    raise RuntimeError("server_did_not_start")


def _pair(base: str, key: str) -> dict[str, str]:
    response = httpx.post(f"{base}/pair", headers={"Authorization": f"Bearer {key}"}, timeout=10)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _plan(base: str, headers: dict[str, str], text: str):
    return httpx.post(
        f"{base}/commands",
        headers=headers,
        json={"text": text, "mode": "plan"},
        timeout=20,
    )


def test_ce133_account_cap_stops_unbounded_tasks_and_leaves_the_other_account(tmp_path, monkeypatch):
    _cfg, base, server, thread = _serve(tmp_path, monkeypatch, max_tasks_per_account=3)
    try:
        owner = _pair(base, OWNER_KEY)
        other = _pair(base, USER_B_KEY)
        tracemalloc.start()
        started = time.perf_counter()
        created = []
        for index in range(3):
            response = _plan(base, owner, f"Plan outline {index}")
            assert response.status_code == 200, response.text
            created.append(response.json()["task_id"])
        blocked = _plan(base, owner, "Plan outline overflow")
        elapsed = time.perf_counter() - started
        _current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert blocked.status_code == 409
        assert blocked.json()["detail"] == "task_capacity"
        owner_tasks = httpx.get(f"{base}/tasks", headers=owner, timeout=10).json()
        owner_rows = owner_tasks if isinstance(owner_tasks, list) else owner_tasks.get("tasks") or []
        assert len(owner_rows) == 3
        assert {row["task_id"] for row in owner_rows} == set(created)
        fair = _plan(base, other, "Plan outline for the other account")
        assert fair.status_code == 200, fair.text
        other_tasks = httpx.get(f"{base}/tasks", headers=other, timeout=10).json()
        other_rows = other_tasks if isinstance(other_tasks, list) else other_tasks.get("tasks") or []
        assert len(other_rows) == 1
        assert other_rows[0]["task_id"] == fair.json()["task_id"]
        hidden = httpx.get(f"{base}/tasks/{created[0]}", headers=other, timeout=10)
        assert hidden.status_code == 404
        assert elapsed < 20
        assert peak < 40_000_000
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def test_ce133_concurrent_plans_do_not_exceed_the_account_cap(tmp_path, monkeypatch):
    _cfg, base, server, thread = _serve(tmp_path, monkeypatch, max_tasks_per_account=3)
    try:
        owner = _pair(base, OWNER_KEY)
        barrier = Barrier(6)

        def worker(index: int):
            barrier.wait(timeout=10)
            return _plan(base, owner, f"Concurrent outline {index}")

        with ThreadPoolExecutor(max_workers=6) as pool:
            pending = [pool.submit(worker, index) for index in range(6)]
            responses = [item.result(timeout=30) for item in pending]
        accepted = [item for item in responses if item.status_code == 200]
        refused = [item for item in responses if item.status_code == 409]
        assert len(accepted) == 3, [item.text for item in responses]
        assert len(refused) == 3
        assert all(item.json()["detail"] == "task_capacity" for item in refused)
        listed = httpx.get(f"{base}/tasks", headers=owner, timeout=10).json()
        rows = listed if isinstance(listed, list) else listed.get("tasks") or []
        assert len(rows) == 3
        for index in range(4):
            queued = httpx.post(f"{base}/tasks/queue", headers=owner, json={"label": f"job-{index}"}, timeout=10)
            assert queued.status_code == 200, queued.text
        observed = []
        deadline = time.time() + 4
        while time.time() < deadline:
            status = httpx.get(f"{base}/tasks/queue", headers=owner, timeout=10).json()
            observed.append(status["active"])
            assert status["cap"] == 2
            assert status["active"] <= 2
            if status["jobs"] and all(job["status"] == "completed" for job in status["jobs"]):
                break
            time.sleep(0.05)
        final = httpx.get(f"{base}/tasks/queue", headers=owner, timeout=10).json()
        assert max(observed) <= 2
        assert all(job["status"] == "completed" for job in final["jobs"])
        assert len(final["jobs"]) == 4
    finally:
        server.should_exit = True
        thread.join(timeout=5)
