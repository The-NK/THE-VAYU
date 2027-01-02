"""Stream recovery, backoff cancel, provider outage, and resource bounds."""

from __future__ import annotations

import json
import socket
import threading
import time
import tracemalloc
from pathlib import Path

import httpx
import pytest
import uvicorn
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "W" * 36


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **cfg_kw) -> tuple[VayuConfig, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        **cfg_kw,
    )
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return cfg, client


def _serve(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(
        VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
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


def test_exec285_disconnect_resume_matches_the_stored_task(tmp_path, monkeypatch):
    app, server, thread, base = _serve(tmp_path, monkeypatch)
    try:
        with httpx.Client(timeout=10) as client:
            token = client.post(base + "/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()[
                "token"
            ]
            headers = {"Authorization": f"Bearer {token}"}
            client.patch(base + "/permissions/files.sandbox", headers=headers, json={"granted": True})
            stream_id = None
            with client.stream(
                "POST",
                base + "/commands/stream",
                headers=headers,
                json={"text": "Write note disconnect-exec", "mode": "agent"},
            ) as response:
                for line in response.iter_lines():
                    if line:
                        first = json.loads(line)
                        stream_id = first["stream_id"]
                        assert first["seq"] == 1
                        break
                resumed = None
                for _ in range(120):
                    resumed = client.get(
                        base + f"/commands/streams/{stream_id}",
                        headers=headers,
                        params={"after_seq": 1},
                    )
                    if resumed.status_code == 200:
                        break
                    assert resumed.status_code == 409, resumed.text
                    time.sleep(0.05)
                assert resumed is not None and resumed.status_code == 200, resumed.text
                replay = [json.loads(line) for line in resumed.text.splitlines() if line]
                assert replay
                tasks = client.get(base + "/tasks", headers=headers).json()
                assert tasks
                status = tasks[-1]["status"]
                notes = list((tmp_path / "data" / "sandbox_workspace").rglob("*.md"))
                if status == "cancelled":
                    assert notes == []
                    assert replay[-1]["state"] in {"interrupted", "cancelled"}
                else:
                    assert status == "completed"
                    assert len(notes) == 1
                    assert replay[-1]["task"]["status"] == "completed"
                    assert replay[-1]["state"] != "interrupted"
    finally:
        server.should_exit = True
        thread.join(timeout=3)
    del app


def test_exec286_repeated_stream_seq_is_deduplicated(tmp_path, monkeypatch):
    _cfg, client = _client(tmp_path, monkeypatch)
    client.patch("/permissions/files.sandbox", json={"granted": True})
    streamed = client.post("/commands/stream", json={"text": "Write note dedupe-exec", "mode": "agent"})
    events = [json.loads(line) for line in streamed.text.splitlines() if line]
    stream_id = events[0]["stream_id"]
    record = client.app.state.stream_logs[stream_id]
    record["events"].append(dict(events[1]))
    resumed = client.get(f"/commands/streams/{stream_id}", params={"after_seq": 0})
    replay = [json.loads(line) for line in resumed.text.splitlines() if line]
    seqs = [item["seq"] for item in replay]
    assert seqs == sorted(set(seqs))
    assert seqs == [item["seq"] for item in events]


def test_exec287_cancel_during_backoff_makes_no_further_call(tmp_path, monkeypatch):
    _cfg, client = _client(tmp_path, monkeypatch)
    scheduled = client.post("/providers/backoff", json={"delay_ms": 400})
    assert scheduled.status_code == 200, scheduled.text
    assert scheduled.json()["state"] == "scheduled"
    cancelled = client.post("/providers/backoff/cancel")
    assert cancelled.status_code == 200, cancelled.text
    time.sleep(0.5)
    status = client.get("/providers/backoff").json()
    assert status["calls"] == 0
    assert status["state"] == "cancelled"


def test_exec288_local_tools_continue_when_cloud_is_unavailable(tmp_path, monkeypatch):
    _cfg, client = _client(tmp_path, monkeypatch)
    caps = client.get("/capabilities").json()
    assert caps["cloud_tasks"]["status"] == "unavailable"
    assert all(mode["status"] == "available" for mode in caps["modes"])
    calc = client.post("/commands", json={"text": "calculate 2 + 2", "mode": "ask"}).json()
    assert calc["status"] == "completed"
    assert "4" in calc["summary"]
    plan = client.post("/commands", json={"text": "Plan a two step outline", "mode": "plan"}).json()
    assert plan["status"] == "planned"
    vision = client.post(
        "/providers/route", json={"text": "describe image", "require_vision": True}
    ).json()
    assert vision["model"]["error"] == "no_vision_model_configured"


def test_exec289_warm_health_and_skills_timings_are_recorded(tmp_path, monkeypatch):
    _cfg, client = _client(tmp_path, monkeypatch)
    samples = []
    for index in range(200):
        path = "/health" if index % 2 == 0 else "/skills"
        started = time.perf_counter()
        response = client.get(path)
        samples.append(time.perf_counter() - started)
        assert response.status_code == 200
    ordered = sorted(samples)
    p50 = ordered[int(0.50 * (len(ordered) - 1))]
    p95 = ordered[int(0.95 * (len(ordered) - 1))]
    assert p50 > 0
    assert p95 >= p50
    assert p95 < 2
    artifact = tmp_path / "timings.json"
    artifact.write_text(json.dumps({"p50_s": p50, "p95_s": p95, "n": 200}), encoding="utf-8")
    assert artifact.is_file()


def test_exec290_queue_keeps_at_most_two_jobs_active(tmp_path, monkeypatch):
    _cfg, client = _client(tmp_path, monkeypatch)
    for index in range(5):
        queued = client.post("/tasks/queue", json={"label": f"job-{index}"})
        assert queued.status_code == 200, queued.text
    observed_active = []
    deadline = time.time() + 3
    while time.time() < deadline:
        status = client.get("/tasks/queue").json()
        observed_active.append(status["active"])
        assert status["cap"] == 2
        assert status["active"] <= 2
        assert status["active"] + status["queued"] + sum(
            1 for job in status["jobs"] if job["status"] == "completed"
        ) == 5
        if all(job["status"] == "completed" for job in status["jobs"]):
            break
        time.sleep(0.05)
    assert max(observed_active) <= 2
    assert max(observed_active) >= 1
    final = client.get("/tasks/queue").json()
    assert all(job["status"] == "completed" for job in final["jobs"])
    assert final["active"] == 0
    assert final["queued"] == 0


def test_exec291_large_permitted_document_stays_bounded(tmp_path, monkeypatch):
    _cfg, client = _client(tmp_path, monkeypatch)
    content = ("bounded line\n" * 800)[:12000]
    tracemalloc.start()
    analyzed = client.post("/artifacts/analyze", json={"filename": "long.txt", "content": content})
    _current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert analyzed.status_code == 200, analyzed.text
    assert analyzed.json()["bounded"] is True
    assert analyzed.json()["bytes"] == len(content.encode("utf-8"))
    assert peak < 20_000_000
    rejected = client.post(
        "/artifacts/analyze",
        json={"filename": "too-long.txt", "content": "x" * 12001},
    )
    assert rejected.status_code == 422


def test_exec293_storage_limit_keeps_the_previous_note(tmp_path, monkeypatch):
    cfg, client = _client(tmp_path, monkeypatch)
    client.patch("/permissions/files.sandbox", json={"granted": True})
    first = client.post("/notes", json={"title": "Keep", "content": "small note"})
    assert first.status_code == 200, first.text
    used = sum(path.stat().st_size for path in cfg.data_dir.rglob("*") if path.is_file())
    object.__setattr__(client.app.state.vayu.config, "storage_limit_bytes", used)
    blocked = client.post("/notes", json={"title": "Large", "content": "x" * 200})
    assert blocked.status_code == 507
    assert blocked.json()["detail"] == "storage_limit_exceeded"
    listed = client.get("/notes").json()
    notes = listed["notes"] if isinstance(listed, dict) else listed
    assert any(item["content"] == "small note" for item in notes)
    assert all(item["title"] != "Large" for item in notes)
