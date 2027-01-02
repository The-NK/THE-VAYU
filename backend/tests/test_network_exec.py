"""Slow-network responsiveness and offline research checks."""

from __future__ import annotations

import socket
import threading
import time
from pathlib import Path

import httpx
import pytest
import uvicorn
from cryptography.fernet import Fernet

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "P" * 36


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def _serve(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(
        VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    )
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    for _ in range(80):
        try:
            if httpx.get(base + "/health", timeout=0.2).status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.05)
    else:
        raise AssertionError("server did not start")
    return app, server, thread, base


def test_exec283_health_stays_responsive_during_600ms_delay(tmp_path, monkeypatch):
    app, server, thread, base = _serve(tmp_path, monkeypatch)

    def slow_search(*args, **kwargs):
        del args, kwargs
        time.sleep(0.6)
        return []

    app.state.vayu.research.live_provider.search = slow_search
    try:
        with httpx.Client(timeout=10.0) as client, httpx.Client(timeout=10.0) as health_client:
            token = client.post(base + "/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()[
                "token"
            ]
            headers = {"Authorization": f"Bearer {token}"}
            outcome: dict[str, float | int | str] = {}

            def query():
                started = time.perf_counter()
                response = client.post(
                    base + "/research/query",
                    headers=headers,
                    json={"query": "public climate report"},
                )
                outcome["status"] = response.status_code
                outcome["elapsed"] = time.perf_counter() - started
                outcome["research"] = response.json().get("status", "")

            worker = threading.Thread(target=query)
            worker.start()
            time.sleep(0.05)
            samples = []
            while worker.is_alive():
                started = time.perf_counter()
                health = health_client.get(base + "/health")
                samples.append((health.status_code, time.perf_counter() - started))
                time.sleep(0.04)
            worker.join()
            assert outcome["status"] == 200
            assert float(outcome["elapsed"]) >= 0.6
            assert samples
            assert all(code == 200 for code, _elapsed in samples)
            assert max(elapsed for _code, elapsed in samples) < 0.25
    finally:
        server.should_exit = True
        thread.join(timeout=3)


def test_exec284_offline_research_returns_no_fabricated_result(tmp_path, monkeypatch):
    app, server, thread, base = _serve(tmp_path, monkeypatch)

    def offline(*args, **kwargs):
        del args, kwargs
        raise OSError("network unavailable")

    app.state.vayu.research.live_provider.search = offline
    try:
        with httpx.Client(timeout=10.0) as client:
            token = client.post(base + "/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()[
                "token"
            ]
            headers = {"Authorization": f"Bearer {token}"}
            response = client.post(
                base + "/research/query",
                headers=headers,
                json={"query": "public climate report"},
            )
            assert response.status_code == 200, response.text
            body = response.json()
            assert body["status"] == "unavailable"
            assert body["citations"] == []
            assert body["evidence"] == []
            assert "No fabricated citations" in (body.get("uncertainty_note") or "")
            assert "calculate locally" in body["offline_actions"]
            assert body["answer"]["grounded"] is False
    finally:
        server.should_exit = True
        thread.join(timeout=3)
