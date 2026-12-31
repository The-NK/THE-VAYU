"""Read-only, draft, confirmation, cancellation, error, and unsupported cases."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "W" * 36


@pytest.fixture
def owner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    client = TestClient(app)
    client.headers["Authorization"] = (
        "Bearer " + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    client.patch("/permissions/files.sandbox", json={"granted": True})
    return client


def test_negative_workflow_cases_check_outputs(owner: TestClient):
    readonly = owner.post("/commands", json={"text": "calculate 2 + 2", "mode": "ask"}).json()
    assert readonly["summary"] == "2 + 2 = 4"
    assert readonly["status"] == "completed"

    draft = owner.post("/commands", json={"text": "List events", "mode": "plan"}).json()
    assert draft["status"] in {"planned", "completed"}
    assert draft["summary"]

    note = owner.post("/notes", json={"title": "Lab", "content": "Sample 7 used 12 mL"})
    assert note.status_code == 200
    note_id = note.json()["note_id"]
    waiting = owner.post(
        "/commands",
        json={"text": f"Change {note_id} to Sample 7 used 15 mL", "mode": "agent"},
    ).json()
    assert waiting["status"] == "awaiting_confirmation"
    unchanged = owner.get("/notes").json()
    assert unchanged[0]["content"] == "Sample 7 used 12 mL"

    cancelled = owner.post(f"/tasks/{waiting['task_id']}/cancel").json()
    assert cancelled["status"] == "cancelled"
    assert "No further actions" in cancelled["summary"]
    still = owner.get("/notes").json()
    assert still[0]["content"] == "Sample 7 used 12 mL"

    error = owner.post("/commands", json={"text": "List events", "mode": "agent", "extra": True})
    assert error.status_code == 422

    refused = owner.post("/code/inspect", json={"project_name": "demo", "action": "execute"})
    assert refused.status_code == 403
    assert refused.json()["detail"]
