"""Task plans keep typed steps, local calculation, limits and final results."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "T" * 36


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    test_client = TestClient(app)
    test_client.headers["Authorization"] = (
        "Bearer "
        + test_client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    test_client.patch("/permissions/files.sandbox", json={"granted": True})
    test_client.patch("/permissions/calendar.events", json={"granted": True})
    test_client.patch("/permissions/browser.research", json={"granted": True})
    test_client.app_ref = app
    return test_client


def test_plan_records_typed_steps_dependencies_and_effects(client: TestClient):
    planned = client.post(
        "/commands",
        json={"text": "Write note buy coffee then List notes", "mode": "plan"},
    ).json()
    assert planned["status"] == "planned"
    assert planned["steps"][0]["proposal"]["action_type"] == "create_note"
    assert planned["steps"][0]["proposal"]["parameters"]["content"]
    assert planned["stages"][0]["effect"] == "local_reversible"
    assert planned["stages"][1]["depends_on"] == 0
    assert planned["stages"][1]["effect"] == "read_only"
    assert planned["final_result"]["next_action"] == "Review the plan before any action runs."
    listed_after_plan = client.post("/commands", json={"text": "List notes", "mode": "agent"}).json()
    assert "buy coffee" not in listed_after_plan["summary"]

    calculated = client.post("/commands", json={"text": "calculate 2 + 2", "mode": "ask"}).json()
    assert calculated["status"] == "completed"
    assert calculated["steps"][0]["skill_id"] == "math.calculator"
    assert calculated["summary"] == "2 + 2 = 4"
    assert calculated["stages"][0]["effect"] == "read_only"
    assert calculated["final_result"]["verified_outputs"] == ["2 + 2 = 4"]
    assert calculated["final_result"]["failures"] == []


def test_step_limit_and_missing_note_report_failures(client: TestClient):
    overflow = client.post(
        "/commands",
        json={
            "text": "List events then List events then List events then List events then List events then List events",
            "mode": "agent",
        },
    ).json()
    assert overflow["status"] == "failed"
    assert overflow["summary"] == "Too many steps. Nothing ran."
    assert overflow["final_result"]["failures"]
    assert overflow["final_result"]["next_action"] == "Review the failed step before retrying."

    missing = client.post(
        "/commands",
        json={"text": "Which note says 99 mL?", "mode": "ask"},
    ).json()
    assert missing["status"] == "completed"
    assert "No authorized note matches" in missing["summary"]
    assert missing["final_result"]["verified_outputs"]


def test_task_limits_stop_extra_tool_retrieval_provider_and_duration(client: TestClient):
    limits = client.post("/commands", json={"text": "calculate 2 + 2", "mode": "ask"}).json()
    assert limits["stages"][0]["budget"]["max_duration_ms"] == 15000
    assert limits["stages"][0]["budget"]["max_provider_requests"] == 2
    assert limits["stages"][0]["budget"]["max_retrieval"] == 3
    assert limits["stages"][0]["budget"]["max_tool_calls"] == 5
    assert limits["context_snapshot"]["task_usage"]["provider_requests"] == 0
    assert limits["context_snapshot"]["task_usage"]["tool_calls"] == 1

    runtime = client.app_ref.state.vayu.orchestrator
    runtime.task_limits["max_tool_calls"] = 1
    overflow = client.post(
        "/commands",
        json={"text": "List notes then List events", "mode": "agent"},
    ).json()
    assert overflow["status"] == "failed"
    assert "tool-call limit" in overflow["summary"]
    assert overflow["steps"][1]["status"] == "failed"

    runtime.task_limits["max_tool_calls"] = 5
    runtime.task_limits["max_retrieval"] = 1
    retrieved = client.post(
        "/commands",
        json={
            "text": (
                "Research https://en.wikipedia.org/wiki/Python then "
                "Research https://en.wikipedia.org/wiki/Rust"
            ),
            "mode": "agent",
        },
    ).json()
    assert retrieved["status"] == "failed"
    assert "retrieval limit" in retrieved["summary"]

    runtime.task_limits["max_retrieval"] = 3
    runtime.task_limits["max_provider_requests"] = 0
    provider = client.post("/commands", json={"text": "calculate 3 + 1", "mode": "ask"}).json()
    assert provider["status"] == "failed"
    assert "provider-request limit" in provider["summary"]

    runtime.task_limits["max_provider_requests"] = 2
    runtime.task_limits["max_duration_ms"] = 0
    timed = client.post("/commands", json={"text": "calculate 4 + 1", "mode": "ask"}).json()
    assert timed["status"] == "failed"
    assert "duration limit" in timed["summary"]


def test_failed_read_replans_without_expanding_privileges(client: TestClient):
    missing = client.post(
        "/commands",
        json={"text": "Read file notes/missing.md then List notes", "mode": "agent"},
    ).json()
    assert missing["status"] == "failed"
    assert missing["steps"][0]["status"] == "failed"
    assert missing["steps"][1]["status"] == "completed"
    assert missing["context_snapshot"]["replan"]["privileges_expanded"] is False
    assert missing["plan_version"] == 2

    blocked_write = client.post(
        "/commands",
        json={"text": "Read file notes/missing.md then Delete file notes/missing.md", "mode": "agent"},
    ).json()
    assert blocked_write["status"] == "awaiting_confirmation"
    blocked_write = client.post(
        f"/tasks/{blocked_write['task_id']}/confirm",
        json={
            "approved": True,
            "approval_id": blocked_write["approval_id"],
            "approval_digest": blocked_write["approval_digest"],
            "plan_version": blocked_write["plan_version"],
        },
    ).json()
    assert blocked_write["steps"][0]["status"] == "failed"
    assert blocked_write["steps"][1]["status"] == "skipped"
    assert "Nothing further ran" in (blocked_write["steps"][1]["result_summary"] or "")
    assert blocked_write["context_snapshot"]["replan"]["privileges_expanded"] is False

    client.patch("/permissions/files.sandbox", json={"granted": False})
    denied = client.post(
        "/commands",
        json={"text": "Read file notes/missing.md then List notes", "mode": "agent"},
    ).json()
    assert denied["steps"][0]["status"] == "blocked"
    sandbox = next(
        item for item in client.get("/capabilities").json()["tools"] if item["id"] == "files.sandbox"
    )
    assert sandbox["granted"] is False


def test_completed_note_is_checkpointed_and_not_repeated(client: TestClient):
    created = client.post(
        "/commands",
        json={"text": "Write note checkpoint-once", "mode": "agent"},
    ).json()
    assert created["status"] == "completed"
    assert created["context_snapshot"]["checkpoint"]["results"]
    before = client.post("/commands", json={"text": "List notes", "mode": "agent"}).json()["summary"]
    task = client.app_ref.state.vayu.orchestrator.tasks[created["task_id"]]
    client.app_ref.state.vayu.orchestrator._execute_task_steps(task)
    after = client.post("/commands", json={"text": "List notes", "mode": "agent"}).json()["summary"]
    assert before == after
    assert before.count("notes/") == 1
    replay = client.post(f"/tasks/{created['task_id']}/execute", json={"device": "desktop"})
    assert replay.status_code == 400

