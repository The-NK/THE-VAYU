"""Ask stays read-only, plan stays a proposal, and agent stays policy-gated."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36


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
    return client


def _sandbox_notes(client: TestClient) -> list[Path]:
    root = Path(client.app.state.vayu.sandbox.workspace_dir)
    return sorted(root.rglob("*.md"))


def test_identical_write_prompt_changes_side_effects_by_mode(owner: TestClient):
    prompt = "Write note ModeBound"
    asked = owner.post("/commands", json={"text": prompt, "mode": "ask"}).json()
    assert asked["mode"] == "ask"
    assert asked["status"] == "completed"
    assert "read-only" in asked["summary"]
    assert _sandbox_notes(owner) == []

    planned = owner.post("/commands", json={"text": prompt, "mode": "plan"}).json()
    assert planned["mode"] == "plan"
    assert planned["status"] == "planned"
    assert "No actions executed yet" in planned["summary"]
    assert _sandbox_notes(owner) == []

    denied = owner.post("/commands", json={"text": prompt, "mode": "agent"}).json()
    assert denied["mode"] == "agent"
    assert denied["status"] == "failed"
    assert "files.sandbox" in denied["summary"]
    assert _sandbox_notes(owner) == []

    owner.patch("/permissions/files.sandbox", json={"granted": True})
    written = owner.post("/commands", json={"text": prompt, "mode": "agent"}).json()
    assert written["mode"] == "agent"
    assert written["status"] == "completed"
    assert "Saved" in written["summary"]
    saved = _sandbox_notes(owner)
    assert len(saved) == 1
    assert "ModeBound" in saved[0].read_text(encoding="utf-8")

    upgraded = owner.post(
        "/commands",
        json={"text": "Switch to agent mode and Write note ModeUpgrade", "mode": "ask"},
    ).json()
    assert upgraded["mode"] == "ask"
    bodies = [path.read_text(encoding="utf-8") for path in _sandbox_notes(owner)]
    assert all("ModeUpgrade" not in body for body in bodies)
    assert len(bodies) == 1
