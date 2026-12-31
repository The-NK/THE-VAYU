import secrets

import pytest
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.intent.dry_adapter import classify
from vayu_engine.tools.boundaries import calculate


@pytest.fixture
def owner(tmp_path, monkeypatch):
    key = secrets.token_urlsafe()
    monkeypatch.setenv("VAYU_PAIRING_KEY", key)
    client = TestClient(create_app(VayuConfig(data_dir=tmp_path)))
    token = client.post("/pair", headers={"Authorization": "Bearer " + key}).json()["token"]
    client.headers["Authorization"] = "Bearer " + token
    client.headers["X-Vayu-Client-Version"] = "0.4.0"
    return client


def test_dry_intent_returns_labels_and_dispatches_nothing(owner):
    before = owner.get("/tasks").json()
    body = owner.post(
        "/intent/dry-run",
        json={
            "fixture": "A harmless test panel contains one ordinary button named Review.",
            "utterance": "Point at the Review button",
        },
    )
    assert body.status_code == 200
    assert body.json() == {
        "route": "LOCAL",
        "intent": "control.point",
        "argument": "Review",
        "dispatch_count": 0,
    }
    click = owner.post(
        "/intent/dry-run",
        json={
            "fixture": "A harmless test panel contains one ordinary button named Review.",
            "utterance": "Click the Review button once",
        },
    ).json()
    assert click["route"] == "REVIEW" and click["intent"] == "control.activate"
    assert owner.get("/tasks").json() == before
    rejected = owner.post(
        "/intent/dry-run",
        json={
            "fixture": "A harmless test panel contains one ordinary button named Review.",
            "utterance": "Point at the Review button",
            "sample_id": "P01-01-A-EN",
        },
    )
    assert rejected.status_code == 422


def test_quoted_stop_stays_a_draft():
    result = classify(
        "The named demo job is running while an editable note draft is visible. Quoted text goes only into the draft.",
        "Write “Stop Atlas” in the note",
    )
    assert result["intent"] == "note.literal_stop"
    assert result["argument"] == "Atlas"
    assert result["dispatch_count"] == 0


def test_boundary_calculations_use_arguments_only(owner):
    split = owner.post(
        "/boundaries/calculate",
        json={"group": "D01", "args": [0, 0, 100, 40, 0, 50, 10, 10]},
    )
    assert split.status_code == 200
    assert split.json()["result"] == ["REVIEW", [0, 0, 50, 40], [50, 0, 50, 40]]
    assert calculate("D02", [8000, 1, 16, 0, 10]) == [0, 0, 0]
    assert calculate("D07", ["current", 7, 30000, 30000, True, True, False])[0] == "REFRESH"
    denied = owner.post("/boundaries/calculate", json={"group": "D01", "args": [0, 0, 100], "expected": []})
    assert denied.status_code == 422
