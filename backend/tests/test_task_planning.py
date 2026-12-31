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
