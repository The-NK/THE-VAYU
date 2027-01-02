"""Recovery, concurrency, SSRF credential endpoints, and slow-work responsiveness."""

from __future__ import annotations

import errno
import hashlib
import os
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
import uvicorn
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "R" * 36
USER_B_KEY = "S" * 36
USER_C_KEY = "T" * 36


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY},user_c:{USER_C_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _grant(client: TestClient, owner: dict[str, str], permission: str, account_id: str) -> None:
    response = client.patch(
        f"/permissions/{permission}",
        headers=owner,
        json={"granted": True, "account_id": account_id},
    )
    assert response.status_code == 200, response.text


class _LiveEngine:
    def __init__(self, app):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=self.port, log_level="error")
        )
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.thread.start()
        deadline = time.monotonic() + 10
        while not self.server.started:
            assert self.thread.is_alive()
            assert time.monotonic() < deadline
            time.sleep(0.02)
        self.base = f"http://127.0.0.1:{self.port}"

    def close(self) -> None:
        self.server.should_exit = True
        self.thread.join(10)

    def pair(self, key: str) -> dict[str, str]:
        response = httpx.post(
            f"{self.base}/pair",
            headers={"Authorization": f"Bearer {key}"},
            timeout=10,
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['token']}"}


@pytest.fixture
def live_engine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY},user_c:{USER_C_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    engine = _LiveEngine(app)
    try:
        yield cfg, app, engine
    finally:
        engine.close()


def test_at345_delay_before_write_retries_once_and_keeps_one_note(tmp_path, monkeypatch):
    cfg, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note DelayBefore", "mode": "plan", "device": "desktop"},
    ).json()
    tools = app.state.vayu.tools
    original = tools.create_sandbox_note
    calls = {"count": 0}

    def delayed_note(**kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            raise TimeoutError("response delayed before write")
        return original(**kwargs)

    monkeypatch.setattr(tools, "create_sandbox_note", delayed_note)
    executed = client.post(
        f"/tasks/{planned['task_id']}/execute",
        headers=headers,
        json={"device": "desktop"},
    )
    assert executed.status_code == 200
    assert executed.json()["status"] == "uncertain"
    assert calls["count"] == 1
    assert list(cfg.data_dir.rglob("*.md")) == []
    resumed = client.post(f"/tasks/{planned['task_id']}/resume", headers=headers)
    assert resumed.status_code == 200
    body = resumed.json()
    assert body["context_snapshot"]["resume_order"] == ["verify", "retry"]
    assert body["context_snapshot"]["state_verification"]["matched"] is False
    assert body["status"] == "completed"
    assert calls["count"] == 2
    assert len(list(cfg.data_dir.rglob("*.md"))) == 1
    assert len(body["context_snapshot"]["idempotency_ledger"]) == 1


def test_at345_other_account_cannot_resume(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    other = _pair(client, USER_C_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note IsolatedResume", "mode": "plan", "device": "desktop"},
    ).json()
    denied = client.post(f"/tasks/{planned['task_id']}/resume", headers=other)
    assert denied.status_code == 404


def test_r13606_upgrade_records_the_stage_rebuild_reason(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    planned = client.post(
        "/commands",
        headers=headers,
        json={
            "text": "calculate 2 + 2 then Write note UpgradeStage",
            "mode": "plan",
            "device": "desktop",
        },
    ).json()
    task = app.state.vayu.orchestrator.tasks[planned["task_id"]]
    snapshot = dict(task.context_snapshot)
    snapshot["engine_version"] = "0.0.0-old"
    task.context_snapshot = snapshot
    executed = client.post(
        f"/tasks/{planned['task_id']}/execute",
        headers=headers,
        json={"device": "desktop"},
    )
    assert executed.status_code == 200
    body = executed.json()
    reason = body["context_snapshot"]["stage_rebuild"]
    assert "rebuilt after an upgrade from 0.0.0-old to" in reason
    assert body["status"] == "completed"
    assert body["context_snapshot"]["engine_version"] != "0.0.0-old"


def test_at337_private_custom_endpoint_is_blocked_without_storing_the_secret(
    tmp_path, monkeypatch
):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    secret = "sk-private-endpoint-secret-337"
    blocked = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "custom",
            "label": "loopback",
            "secret_value": secret,
            "endpoint": "https://127.0.0.1/v1",
        },
    )
    assert blocked.status_code == 422
    assert blocked.json()["detail"] == "private_endpoint_blocked"
    listed = client.get("/owner/credentials", headers=owner)
    assert listed.status_code == 200
    blob = blocked.text + listed.text + client.get("/owner/audit", headers=owner).text
    assert secret not in blob
    records = listed.json()["items"]
    assert all(item.get("label") != "loopback" for item in records)

    metadata = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "custom",
            "label": "metadata-host",
            "secret_value": "sk-metadata-endpoint-secret-337",
            "endpoint": "https://169.254.169.254/latest",
        },
    )
    assert metadata.status_code == 422

    stored = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "custom",
            "label": "public-host",
            "secret_value": "sk-public-endpoint-secret-337",
            "endpoint": "https://example.com/v1",
        },
    )
    assert stored.status_code == 200, stored.text
    body = stored.json()
    assert body["endpoint"] == "https://example.com/v1"
    assert "sk-public-endpoint-secret-337" not in stored.text


def test_at337_saved_private_endpoint_is_not_transmitted(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    secret = "sk-saved-private-endpoint-337"
    stored = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "custom",
            "label": "later-private",
            "secret_value": secret,
            "endpoint": "https://example.com/v1",
        },
    ).json()
    rec = app.state.vayu.vault._records[stored["credential_id"]]
    rec["endpoint"] = "https://10.0.0.8/v1"
    checked = client.post(
        f"/owner/credentials/{stored['credential_id']}/test",
        headers=owner,
        json={},
    )
    assert checked.status_code == 200
    body = checked.json()
    assert body["ok"] is False
    assert body["status"] == "private_endpoint_blocked"
    blob = checked.text + client.get("/owner/audit", headers=owner).text
    assert secret not in blob


def test_slow_research_does_not_block_session_reads_or_stop(live_engine):
    cfg, app, engine = live_engine
    owner = engine.pair(OWNER_KEY)
    user_b = engine.pair(USER_B_KEY)
    grant = httpx.patch(
        f"{engine.base}/permissions/files.sandbox",
        headers=owner,
        json={"granted": True, "account_id": "user_b"},
        timeout=10,
    )
    assert grant.status_code == 200, grant.text
    planned = httpx.post(
        f"{engine.base}/commands",
        headers=user_b,
        json={"text": "Write note SlowStop", "mode": "plan", "device": "desktop"},
        timeout=10,
    ).json()

    entered = threading.Event()
    original = app.state.vayu.research.retriever.fetch

    def delayed_fetch(raw_url, *, max_bytes_override=None):
        entered.set()
        time.sleep(3)
        return {
            "url": raw_url,
            "final_url": raw_url,
            "retrieval_status": "retrieved",
            "content_type": "text/plain",
            "text": "delayed public page",
            "quarantined": False,
        }

    app.state.vayu.research.retriever.fetch = delayed_fetch
    query_result: dict[str, object] = {}

    def run_query() -> None:
        response = httpx.post(
            f"{engine.base}/research/query",
            headers=user_b,
            json={"query": "delayed public source", "target_url": "https://example.com/"},
            timeout=20,
        )
        query_result["status"] = response.status_code
        query_result["body"] = response.text

    worker = threading.Thread(target=run_query)
    worker.start()
    assert entered.wait(5)
    started = time.perf_counter()
    session = httpx.get(f"{engine.base}/session/me", headers=user_b, timeout=5)
    session_elapsed = time.perf_counter() - started
    started = time.perf_counter()
    paused = httpx.post(f"{engine.base}/owner/pause", headers=owner, timeout=5)
    pause_elapsed = time.perf_counter() - started
    started = time.perf_counter()
    cancelled = httpx.post(
        f"{engine.base}/tasks/{planned['task_id']}/cancel",
        headers=user_b,
        timeout=5,
    )
    cancel_elapsed = time.perf_counter() - started
    worker.join(10)
    app.state.vayu.research.retriever.fetch = original
    assert session.status_code == 200
    assert paused.status_code == 200, paused.text
    assert cancelled.status_code == 200, cancelled.text
    assert session_elapsed < 1.0
    assert pause_elapsed < 1.0
    assert cancel_elapsed < 1.0
    assert query_result.get("status") in {200, 403, 422}
    assert cfg.data_dir.exists()


def test_at055_concurrent_identical_commands_write_one_note(live_engine):
    cfg, _, engine = live_engine
    owner = engine.pair(OWNER_KEY)
    user_b = engine.pair(USER_B_KEY)
    grant = httpx.patch(
        f"{engine.base}/permissions/files.sandbox",
        headers=owner,
        json={"granted": True, "account_id": "user_b"},
        timeout=10,
    )
    assert grant.status_code == 200

    def submit(_: int):
        return httpx.post(
            f"{engine.base}/commands",
            headers={**user_b, "Idempotency-Key": "same-note"},
            json={"text": "Write note ConcurrentOnce", "mode": "agent", "device": "desktop"},
            timeout=20,
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(submit, range(4)))
    assert all(item.status_code == 200 for item in responses)
    task_ids = {item.json()["task_id"] for item in responses}
    assert len(task_ids) == 1
    assert len(list(cfg.data_dir.rglob("*.md"))) == 1
    tasks = httpx.get(f"{engine.base}/tasks", headers=user_b, timeout=10).json()
    assert len(tasks) == 1


def test_at056_concurrent_deletes_of_one_file_conflict_or_serialize(live_engine):
    cfg, _app, engine = live_engine
    owner = engine.pair(OWNER_KEY)
    grant = httpx.patch(
        f"{engine.base}/permissions/files.sandbox",
        headers=owner,
        json={"granted": True},
        timeout=10,
    )
    assert grant.status_code == 200
    sandbox = cfg.data_dir / "sandbox_workspace"
    target = sandbox / "notes"
    target.mkdir(parents=True, exist_ok=True)
    shared = target / "shared.txt"
    shared.write_text("SHARED", encoding="utf-8")

    def plan_delete() -> dict:
        planned = httpx.post(
            f"{engine.base}/commands",
            headers=owner,
            json={"text": "Delete file notes/shared.txt", "mode": "agent", "device": "desktop"},
            timeout=10,
        )
        assert planned.status_code == 200, planned.text
        body = planned.json()
        assert body["status"] == "awaiting_confirmation"
        return body

    first = plan_delete()
    second = plan_delete()

    def confirm(task: dict):
        return httpx.post(
            f"{engine.base}/tasks/{task['task_id']}/confirm",
            headers=owner,
            json={
                "approved": True,
                "approval_id": task["approval_id"],
                "plan_version": task["plan_version"],
                "approval_digest": task["approval_digest"],
            },
            timeout=20,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(confirm, [first, second]))
    statuses = [item.status_code for item in results]
    bodies = [item.json() if item.headers.get("content-type", "").startswith("application/json") else {} for item in results]
    assert 200 in statuses
    completed = [
        body
        for status, body in zip(statuses, bodies, strict=True)
        if status == 200 and body.get("status") == "completed"
    ]
    failed = [
        body
        for status, body in zip(statuses, bodies, strict=True)
        if status != 200 or body.get("status") in {"failed", "blocked", "cancelled"}
    ]
    assert len(completed) == 1
    assert len(failed) == 1
    assert shared.exists() is False
    del cfg


def test_at313_two_sessions_cannot_both_execute_the_same_lease(live_engine):
    cfg, _, engine = live_engine
    owner = engine.pair(OWNER_KEY)
    second = engine.pair(OWNER_KEY)
    grant = httpx.patch(
        f"{engine.base}/permissions/files.sandbox",
        headers=owner,
        json={"granted": True},
        timeout=10,
    )
    assert grant.status_code == 200
    planned = httpx.post(
        f"{engine.base}/commands",
        headers=owner,
        json={"text": "Write note LeaseRace", "mode": "plan", "device": "desktop"},
        timeout=10,
    ).json()

    def execute(headers: dict[str, str]):
        return httpx.post(
            f"{engine.base}/tasks/{planned['task_id']}/execute",
            headers=headers,
            json={"device": "desktop"},
            timeout=20,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(execute, [owner, second]))
    completed = [
        item.json()
        for item in results
        if item.status_code == 200 and item.json().get("status") == "completed"
    ]
    denied = [
        item
        for item in results
        if item.status_code in {400, 409}
        and item.json().get("detail") in {"duplicate_execution", "handoff_required"}
    ]
    assert len(completed) == 1
    assert len(denied) == 1
    assert len(list(cfg.data_dir.rglob("*.md"))) == 1


def test_at108_owner_secure_add_returns_masked_metadata_only(tmp_path, monkeypatch):
    cfg, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    secret = "sk-owner-secure-add-10800"
    denied = client.post(
        "/owner/credentials",
        headers=user_b,
        json={"provider": "openai", "label": "nope", "secret_value": secret},
    )
    assert denied.status_code == 403
    created = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "secure-add", "secret_value": secret},
    )
    assert created.status_code == 200, created.text
    body = created.json()
    assert body["masked_hint"].endswith("0800")
    assert "secret" not in body
    assert secret not in created.text
    listed = client.get("/owner/credentials", headers=owner)
    audit = client.get("/owner/audit", headers=owner)
    blob = listed.text + audit.text
    assert secret not in blob
    disk = b"".join(path.read_bytes() for path in cfg.data_dir.rglob("*") if path.is_file())
    assert secret.encode() not in disk


def test_at311_interrupted_artifact_save_keeps_the_committed_hash(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    first = client.post(
        "/artifacts/generate",
        headers=owner,
        json={
            "relative_path": "notes/pause-save",
            "title": "Pause",
            "content": "committed-before-pause",
            "format": "md",
        },
    )
    assert first.status_code == 200, first.text
    path = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir / "notes" / "pause-save.md"
    before = path.read_bytes()
    before_hash = hashlib.sha256(before).hexdigest()
    assert first.json()["sha256"] == before_hash

    real_replace = os.replace

    def interrupted(src, dst):
        Path(src).write_bytes(b"HALF")
        raise TimeoutError("paused during artifact save")

    monkeypatch.setattr(os, "replace", interrupted)
    failed = client.post(
        "/artifacts/generate",
        headers=owner,
        json={
            "relative_path": "notes/pause-save",
            "title": "Pause",
            "content": "should-not-land",
            "format": "md",
            "overwrite": True,
        },
    )
    monkeypatch.setattr(os, "replace", real_replace)
    assert failed.status_code == 503
    assert failed.json()["detail"] == "storage_unavailable"
    assert path.read_bytes() == before
    leftovers = list(path.parent.glob("pause-save.md.*.tmp"))
    assert leftovers == []

    resumed = client.post(
        "/artifacts/generate",
        headers=owner,
        json={
            "relative_path": "notes/pause-save",
            "title": "Pause",
            "content": "committed-after-resume",
            "format": "md",
            "overwrite": True,
        },
    )
    assert resumed.status_code == 200, resumed.text
    after = path.read_bytes()
    assert b"committed-after-resume" in after
    assert b"HALF" not in after
    assert resumed.json()["sha256"] == hashlib.sha256(after).hexdigest()
    restarted = TestClient(create_app(app.state.vayu.config))
    headers = _pair(restarted, OWNER_KEY)
    preview = restarted.get(
        "/artifacts/preview",
        headers=headers,
        params={"path": "notes/pause-save.md"},
    )
    assert preview.status_code == 200, preview.text
    assert "committed-after-resume" in preview.text
    assert hashlib.sha256(path.read_bytes()).hexdigest() == resumed.json()["sha256"]


def test_at363_concurrent_ticks_fire_one_slot(live_engine):
    _, _, engine = live_engine
    owner = engine.pair(OWNER_KEY)
    created = httpx.post(
        f"{engine.base}/schedules",
        headers=owner,
        json={
            "title": "Once slot",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T09:00:00+00:00",
        },
        timeout=10,
    )
    assert created.status_code == 200, created.text

    def tick(_: int):
        return httpx.post(
            f"{engine.base}/schedules/tick",
            headers=owner,
            json={"now_utc": "2026-12-30T09:05:00+00:00"},
            timeout=20,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(tick, range(2)))
    assert all(item.status_code == 200 for item in results)
    fired = sum(item.json()["count"] for item in results)
    assert fired == 1
    listed = httpx.get(f"{engine.base}/schedules", headers=owner, timeout=10).json()
    row = next(item for item in listed if item["schedule_id"] == created.json()["schedule_id"])
    assert row["run_count"] == 1


def test_at376_disk_full_keeps_the_prior_task(tmp_path, monkeypatch):
    cfg, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "calculate 3 + 3", "mode": "plan", "device": "desktop"},
    )
    assert planned.status_code == 200
    task_id = planned.json()["task_id"]

    def disk_full(*_args, **_kwargs):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(app.state.vayu.checkpoints, "save", disk_full)
    failed = client.post(
        "/commands",
        headers=headers,
        json={"text": "calculate 4 + 4", "mode": "plan", "device": "desktop"},
    )
    assert failed.status_code == 503
    assert failed.json()["detail"] == "checkpoint_recovery_required"
    blocked = client.get(f"/tasks/{task_id}", headers=headers)
    assert blocked.status_code == 503
    restarted = TestClient(create_app(cfg))
    restored_headers = _pair(restarted, USER_B_KEY)
    restored = restarted.get(f"/tasks/{task_id}", headers=restored_headers)
    assert restored.status_code == 200
    assert restored.json()["raw_input"] == "calculate 3 + 3"
    later = restarted.get("/tasks", headers=restored_headers).json()
    assert [item["raw_input"] for item in later] == ["calculate 3 + 3"]


def test_at253_desktop_job_stays_pending_until_the_receipt_arrives(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    pc = TestClient(app)
    pc.headers.update(owner)
    granted = client.patch(
        "/permissions/desktop.control",
        headers=owner,
        json={"granted": True},
    )
    assert granted.status_code == 200
    enabled = pc.post("/desktop/poll", json={"enabled": True})
    assert enabled.status_code == 200
    opened = client.post(
        "/commands",
        headers=owner,
        json={"text": "open notepad", "device": "android", "mode": "agent"},
    )
    assert opened.status_code == 200, opened.text
    pending = opened.json()
    assert pending["status"] == "executing"
    assert pending["steps"][0]["status"] == "running"
    assert pending["steps"][0]["pc_id"]
    job = pc.post("/desktop/poll", json={"enabled": True}).json()["job"]
    assert job is not None
    shown = client.get(f"/tasks/{pending['task_id']}", headers=owner).json()
    assert shown["status"] == "executing"
    assert shown["steps"][0]["status"] == "running"
    recorded = pc.post(
        f"/desktop/jobs/{job['job_id']}/result",
        json={"outcome": "done", "detail": "Opened Notepad."},
    )
    assert recorded.status_code == 200, recorded.text
    finished = client.get(f"/tasks/{pending['task_id']}", headers=owner).json()
    assert finished["status"] == "completed"
    assert finished["steps"][0]["status"] == "completed"
