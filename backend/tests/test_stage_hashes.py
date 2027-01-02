"""Pending stages resume only when input and dependency hashes still match."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.agent.orchestrator import TaskStatus
from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "H" * 36


def _pair(client: TestClient) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_pending_stage_hashes_gate_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    _pair(owner)
    owner.patch("/permissions/files.sandbox", json={"granted": True})

    planned = owner.post(
        "/commands",
        json={"text": "Write note HashOnce", "mode": "plan", "device": "android"},
    ).json()
    assert planned["stages"][0]["input_hash"]
    assert planned["stages"][0]["dependency_hash"]
    executed = owner.post(f"/tasks/{planned['task_id']}/execute", json={"device": "android"}).json()
    assert executed["status"] == "completed"
    assert len(list(tmp_path.rglob("*.md"))) == 1

    changed = owner.post(
        "/commands",
        json={"text": "Write note HashChanged", "mode": "plan", "device": "android"},
    ).json()
    task = app.state.vayu.orchestrator.tasks[changed["task_id"]]
    task.stages[0]["input_hash"] = "0" * 64
    refused = owner.post(f"/tasks/{changed['task_id']}/execute", json={"device": "android"}).json()
    assert refused["status"] == "failed"
    assert refused["steps"][0]["result_summary"] == (
        "Stage 0 input hash no longer matches. Nothing ran for this stage."
    )
    assert len(list(tmp_path.rglob("*.md"))) == 1

    chained = owner.post(
        "/commands",
        json={"text": "calculate 1 + 1 then calculate 2 + 2", "mode": "plan", "device": "android"},
    ).json()
    assert len(chained["stages"]) == 2
    linked = app.state.vayu.orchestrator.tasks[chained["task_id"]]
    linked.steps[0].status = "completed"
    linked.steps[0].result_summary = "1 + 1 = 2"
    app.state.vayu.orchestrator._refresh_next_dependency(linked, 0)
    linked.steps[0].result_summary = "changed after the stage finished"
    linked.status = TaskStatus.EXECUTING
    app.state.vayu.orchestrator._execute_task_steps(linked)
    assert linked.steps[1].status == "failed"
    assert linked.steps[1].result_summary == (
        "Stage 1 dependency hash no longer matches. Nothing ran for this stage."
    )

    missing = owner.post(
        "/commands",
        json={"text": "Write note HashRebuilt", "mode": "plan", "device": "android"},
    ).json()
    rebuilt = app.state.vayu.orchestrator.tasks[missing["task_id"]]
    rebuilt.stages[0].pop("input_hash")
    restored = owner.post(f"/tasks/{missing['task_id']}/execute", json={"device": "android"}).json()
    assert restored["status"] == "completed"
    assert restored["context_snapshot"]["stage_rebuild"] == (
        "Stage 0 was rebuilt because the saved stage had no input hash."
    )
    assert len(list(tmp_path.rglob("*.md"))) == 2
