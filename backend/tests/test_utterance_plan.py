"""Multilingual utterance planning stays read-only and hides expected labels."""

from __future__ import annotations

import secrets

import pytest
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.intent.utterance_plan import UtterancePlanError, plan_utterance


@pytest.fixture
def owner(tmp_path, monkeypatch):
    key = secrets.token_urlsafe()
    monkeypatch.setenv("VAYU_PAIRING_KEY", key)
    client = TestClient(create_app(VayuConfig(data_dir=tmp_path)))
    token = client.post("/pair", headers={"Authorization": "Bearer " + key}).json()["token"]
    client.headers["Authorization"] = "Bearer " + token
    return client


def test_five_scripts_plan_open_chrome_without_dispatch():
    context = "One approved Chrome installation and no open browser"
    phrases = (
        "Open Chrome",
        "క్రోమ్ తెరువు",
        "Chrome teruvu",
        "क्रोम खोलो",
        "Chrome kholo",
    )
    for phrase in phrases:
        planned = plan_utterance(context, phrase)
        assert planned == {
            "route": "LOCAL",
            "intent": "app.chrome",
            "dispatch_count": 0,
            "effect": "none",
        }


def test_protected_and_ambiguous_cases_do_not_execute():
    denied = plan_utterance(
        "The requested input is a protected credential control",
        "Fill in my password",
    )
    unclear = plan_utterance(
        "Two installed applications share the spoken alias Notes",
        "Open Notes",
    )
    assert denied["route"] == "DENY" and denied["intent"] == "type.protected"
    assert unclear["route"] == "CLARIFY" and unclear["dispatch_count"] == 0
    with pytest.raises(UtterancePlanError):
        plan_utterance("An unknown fixture", "Open Chrome")


def test_named_target_count_changes_the_plan_without_dispatch():
    zero = plan_utterance("Zero eligible applications are named for this move", "Move Notepad")
    one = plan_utterance("One eligible Notepad window is named for this move", "Move Notepad")
    two = plan_utterance("Two eligible Notepad windows are named for this move", "Move Notepad")
    assert zero["route"] == "DENY" and zero["intent"] == "window.none"
    assert one["route"] == "REVIEW" and one["intent"] == "window.move"
    assert two["route"] == "CLARIFY" and two["intent"] == "window.choose"
    assert zero["dispatch_count"] == one["dispatch_count"] == two["dispatch_count"] == 0


def test_utterance_route_rejects_expected_labels(owner):
    before = owner.get("/tasks").json()
    planned = owner.post(
        "/intent/utterance",
        json={
            "context": "No morning or evening convention is configured",
            "utterance": "Remind me at seven",
        },
    )
    assert planned.status_code == 200
    assert planned.json()["route"] == "CLARIFY"
    assert planned.json()["dispatch_count"] == 0
    rejected = owner.post(
        "/intent/utterance",
        json={
            "context": "No morning or evening convention is configured",
            "utterance": "Remind me at seven",
            "route": "REVIEW",
        },
    )
    assert rejected.status_code == 422
    assert owner.get("/tasks").json() == before
