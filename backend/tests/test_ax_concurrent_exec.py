"""Concurrent workers must not execute the same planned action twice."""

from __future__ import annotations

import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import httpx
import uvicorn
from cryptography.fernet import Fernet

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "5" * 36
USER_B_KEY = "6" * 36


def _port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = int(sock.getsockname()[1])
    sock.close()
    return port


def _serve(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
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
                return base, server, thread
        except httpx.HTTPError:
            time.sleep(0.05)
    server.should_exit = True
    raise RuntimeError("server_did_not_start")


def _pair(base: str, key: str = OWNER_KEY) -> dict[str, str]:
    response = httpx.post(f"{base}/pair", headers={"Authorization": f"Bearer {key}"}, timeout=10)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _note_rows(payload):
    if isinstance(payload, list):
        return payload
    return payload.get("items") or payload.get("notes") or []


def test_ax242_two_workers_cannot_execute_the_same_plan_twice(tmp_path, monkeypatch):
    base, server, thread = _serve(tmp_path, monkeypatch)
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
            json={"text": "Write note ConcurrentLease", "mode": "plan"},
            timeout=10,
        )
        assert planned.status_code == 200, planned.text
        task_id = planned.json()["task_id"]
        before = [
            path
            for path in (tmp_path / "data").rglob("*.md")
            if "ConcurrentLease" in path.read_text(encoding="utf-8")
        ]
        assert before == []
        barrier = Barrier(2)

        def worker(device: str):
            barrier.wait(timeout=10)
            return httpx.post(
                f"{base}/tasks/{task_id}/execute",
                headers=owner,
                json={"device": device},
                timeout=20,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = [pool.submit(worker, "desktop"), pool.submit(worker, "android")]
            responses = [item.result(timeout=30) for item in pending]
        codes = sorted(item.status_code for item in responses)
        assert codes == [200, 400], [item.text for item in responses]
        loser = next(item for item in responses if item.status_code == 400)
        assert loser.json()["detail"] == "duplicate_execution"
        winner = next(item for item in responses if item.status_code == 200)
        lease = winner.json()["execution_lease"]
        assert lease
        kept = httpx.get(f"{base}/tasks/{task_id}", headers=owner, timeout=10).json()
        assert kept["execution_lease"] == lease
        matches = [
            path
            for path in (tmp_path / "data").rglob("*.md")
            if "ConcurrentLease" in path.read_text(encoding="utf-8")
        ]
        assert len(matches) == 1
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def test_ax242_concurrent_note_creates_with_one_key_store_one_note(tmp_path, monkeypatch):
    base, server, thread = _serve(tmp_path, monkeypatch)
    try:
        owner = _pair(base)
        httpx.patch(
            f"{base}/permissions/files.sandbox",
            headers=owner,
            json={"granted": True},
            timeout=10,
        )
        barrier = Barrier(2)

        def worker():
            barrier.wait(timeout=10)
            return httpx.post(
                f"{base}/notes",
                headers={**owner, "Idempotency-Key": "ax242-note"},
                json={"title": "Once", "content": "only one row"},
                timeout=20,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = [pool.submit(worker), pool.submit(worker)]
            responses = [item.result(timeout=30) for item in pending]
        assert all(item.status_code == 200 for item in responses), [item.text for item in responses]
        ids = {item.json()["note_id"] for item in responses}
        assert len(ids) == 1
        listed = httpx.get(
            f"{base}/notes",
            headers=owner,
            params={"q": "only one row"},
            timeout=10,
        ).json()
        assert len([row for row in _note_rows(listed) if row.get("content") == "only one row"]) == 1
        other = _pair(base, USER_B_KEY)
        hidden = httpx.get(
            f"{base}/notes",
            headers=other,
            params={"q": "only one row"},
            timeout=10,
        ).json()
        assert _note_rows(hidden) == []
    finally:
        server.should_exit = True
        thread.join(timeout=5)
