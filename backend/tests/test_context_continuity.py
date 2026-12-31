"""Long-context summaries, corrections, consent, and stream isolation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36
USER_KEY = "Z" * 36


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    owner = TestClient(app)
    user = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    owner.patch("/permissions/calendar.events", json={"granted": True})
    owner.patch("/permissions/apps.messaging", json={"granted": True})
    return owner, user


def test_long_context_keeps_unresolved_decision_and_verification(world):
    owner, _user = world
    pending = owner.post(
        "/commands",
        json={"text": "Send message to Ada saying hello", "mode": "agent", "session_id": "long"},
    ).json()
    assert pending["status"] == "awaiting_confirmation"
    last = None
    for index in range(10):
        last = owner.post(
            "/commands",
            json={"text": f"calculate {index} + 1", "mode": "ask", "session_id": "long"},
        ).json()
    window = last["context_snapshot"]["context_window"]
    assert window["omitted_turns"] >= 1
    assert window["unresolved_decisions"][0]["task_id"] == pending["task_id"]
    assert window["unresolved_decisions"][0]["status"] == "awaiting_confirmation"
    assert window["verification_status"] in {"response_checked", "matched", "unverified"}


def test_preference_and_summary_corrections_stay_on_the_owner(world):
    owner, user = world
    owner.post(
        "/memory/preferences",
        json={"key": "detail", "value": "short", "purpose": "answer_detail"},
    )
    corrected = owner.post(
        "/memory/preferences",
        json={"key": "detail", "value": "detailed", "purpose": "answer_detail"},
    ).json()
    assert corrected["value"] == "detailed"
    kept = next(item for item in owner.get("/memory").json()["preferences"] if item["key"] == "detail")
    assert kept["value"] == "detailed"
    owner.post("/memory/projects", json={"name": "Atlas", "summary": "The draft is final."})
    summary = owner.post(
        "/memory/projects/Atlas/summary-correction",
        json={"correction": "The draft is still open."},
    ).json()
    assert summary["summary"] == "The draft is still open."
    assert user.post(
        "/memory/projects/Atlas/summary-correction",
        json={"correction": "stolen"},
    ).status_code == 404


def test_one_approval_does_not_become_durable_consent_or_memory(world):
    owner, _user = world
    before = owner.get("/permissions").json()
    pending = owner.post(
        "/commands",
        json={"text": "Send message to Ada saying hello", "mode": "agent", "session_id": "consent"},
    ).json()
    confirmed = owner.post(
        f"/tasks/{pending['task_id']}/confirm",
        json={
            "approved": True,
            "approval_id": pending["approval_id"],
            "approval_digest": pending["approval_digest"],
            "plan_version": pending["plan_version"],
        },
    ).json()
    assert "Nothing sent" in confirmed["summary"] or "Nothing sent" in (
        confirmed["steps"][0].get("result_summary") or ""
    )
    after = owner.get("/permissions").json()
    assert after == before
    again = owner.post(
        "/commands",
        json={"text": "Send message to Ada saying hello", "mode": "agent", "session_id": "consent"},
    ).json()
    assert again["status"] == "awaiting_confirmation"

    owner.post(
        "/commands",
        json={"text": "calculate 4 + 1", "mode": "ask", "session_id": "temp"},
    )
    exported = owner.get("/memory/export").json()
    assert "4 + 1" not in json.dumps(exported)
    assert exported["memory_enabled"] in {True, False}


def test_streamed_follow_up_does_not_cross_sessions(world):
    owner, user = world
    owner.post(
        "/commands",
        json={"text": "calculate 4 + 1", "mode": "ask", "session_id": "stream_a"},
    )
    events = [
        json.loads(line)
        for line in owner.post(
            "/commands/stream",
            json={"text": "add 2 to that", "mode": "ask", "session_id": "stream_b"},
        ).iter_lines()
        if line
    ]
    task = events[-1]["task"]
    assert "7" not in task["summary"]
    foreign = [
        json.loads(line)
        for line in user.post(
            "/commands/stream",
            json={"text": "add 2 to that", "mode": "ask", "session_id": "stream_a"},
        ).iter_lines()
        if line
    ]
    assert "7" not in foreign[-1]["task"]["summary"]
