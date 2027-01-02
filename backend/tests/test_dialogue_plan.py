"""Guided dialogue plans keep revision and dispatch separate from execution."""

from __future__ import annotations

import secrets

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.intent.dialogue_plan import DialoguePlanError, plan_dialogue_turn, start_dialogue


def test_study_dialogue_revises_layout_and_explains_without_dispatch():
    state = start_dialogue(
        "Study PC has a browser, one Notes window and a separate unsaved editor."
    )
    first = plan_dialogue_turn(state, "Set up my study space")
    second = plan_dialogue_turn(state, "Put Notes on the right instead")
    third = plan_dialogue_turn(state, "Will my editor stay where it is?")
    assert first["intent"] == "study.propose" and first["revision"] == 1
    assert first["field_a"] == "Right" and first["field_b"] == "Left"
    assert second["field_a"] == "Left" and second["field_b"] == "Right" and second["revision"] == 2
    assert third["route"] == "READ" and third["revision"] == 2
    assert first["dispatch_count"] == second["dispatch_count"] == third["dispatch_count"] == 0


def test_correction_before_a_proposal_is_refused():
    state = start_dialogue(
        "Study PC has a browser, one Notes window and a separate unsaved editor."
    )
    try:
        plan_dialogue_turn(state, "Put Notes on the right instead")
    except DialoguePlanError as exc:
        assert "unclassified" in str(exc)
    else:
        raise AssertionError("a correction before the proposal must not invent a plan")
    assert state.revision == 0


@pytest.fixture
def owner(tmp_path, monkeypatch):
    key = secrets.token_urlsafe()
    monkeypatch.setenv("VAYU_PAIRING_KEY", key)
    client = TestClient(create_app(VayuConfig(data_dir=tmp_path)))
    token = client.post("/pair", headers={"Authorization": "Bearer " + key}).json()["token"]
    client.headers["Authorization"] = "Bearer " + token
    return client


def test_dialogue_route_rejects_expected_labels_and_creates_no_task(owner):
    before = owner.get("/tasks").json()
    started = owner.post(
        "/intent/dialogue",
        json={
            "session_id": "s14",
            "fixture": "The test clock reads 30 December 2026 at 23:55 in Asia/Kolkata.",
            "utterance": "Remind me tomorrow at eight in the morning",
        },
    )
    assert started.status_code == 200
    assert started.json()["field_a"] == "31 Dec"
    assert started.json()["field_b"] == "08:00"
    revised = owner.post(
        "/intent/dialogue",
        json={"session_id": "s14", "utterance": "Half an hour later"},
    )
    assert revised.json()["field_b"] == "08:30"
    rejected = owner.post(
        "/intent/dialogue",
        json={"session_id": "s14", "utterance": "Which day is that?", "route": "REVIEW"},
    )
    assert rejected.status_code == 422
    missing = owner.post(
        "/intent/dialogue",
        json={"session_id": "other", "utterance": "Which day is that?"},
    )
    assert missing.status_code == 422
    assert owner.get("/tasks").json() == before


def test_dialogue_session_does_not_cross_accounts(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", "O" * 36)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", "user_b:" + "B" * 36)
    client = TestClient(
        create_app(
            VayuConfig(
                data_dir=tmp_path,
                encryption_key=Fernet.generate_key().decode("ascii"),
            )
        )
    )
    owner = client.post("/pair", headers={"Authorization": "Bearer " + "O" * 36}).json()["token"]
    other = client.post("/pair", headers={"Authorization": "Bearer " + "B" * 36}).json()["token"]
    started = client.post(
        "/intent/dialogue",
        headers={"Authorization": "Bearer " + owner},
        json={
            "session_id": "shared",
            "fixture": "The test clock reads 30 December 2026 at 23:55 in Asia/Kolkata.",
            "utterance": "Remind me tomorrow at eight in the morning",
        },
    )
    assert started.status_code == 200
    foreign = client.post(
        "/intent/dialogue",
        headers={"Authorization": "Bearer " + other},
        json={"session_id": "shared", "utterance": "Half an hour later"},
    )
    assert foreign.status_code == 422
