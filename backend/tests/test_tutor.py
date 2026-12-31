"""Local tutoring modes, checked math, exports and citation limits."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36
USER_KEY = "Z" * 36


@pytest.fixture
def clients(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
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
    owner.patch("/permissions/files.sandbox", json={"granted": True})
    return owner, user, app


def test_tutor_modes_math_hints_and_exports(clients):
    owner, _user, _app = clients
    caps = owner.get("/capabilities").json()["tutor"]
    assert caps["local"] is True
    assert caps["provider_sent"] is False

    hint = owner.post("/commands", json={"text": "Give a hint for 12 * 3", "mode": "ask"}).json()
    assert hint["status"] == "completed"
    assert hint["steps"][0]["proposal"]["action_type"] == "tutor_reply"
    assert "36" not in hint["summary"]
    assert "full solution is not included" in hint["summary"] or "Read the expression" in hint["summary"]

    solved = owner.post("/tutor", json={"text": "Solve 12 * 3"}).json()
    assert solved["kind"] == "solution"
    assert solved["checked_result"] == "36"
    assert solved["verification"] == "calculator"
    assert solved["complete_solution"] is True
    assert solved["curriculum_guessed"] is False

    explained = owner.post(
        "/tutor",
        json={"text": "Explain fractions for a 10 year old"},
    ).json()
    assert explained["kind"] == "explain"
    assert explained["depth"] == "short"
    assert explained["curriculum_guessed"] is False
    assert explained["requested_curriculum"] is None

    practice = owner.post("/tutor", json={"text": "Practice questions about fractions"}).json()
    assert "original numbers" in practice["answer"]
    assert practice["checked_result"] == "7"

    example = owner.post("/tutor", json={"text": "Example problem about addition"}).json()
    assert "13" in example["answer"]
    assert example["verification"] == "calculator"

    notes = owner.post("/tutor", json={"text": "Revision notes about fractions"}).json()
    created = owner.post(
        "/artifacts/generate",
        json={
            "relative_path": "fractions.md",
            "title": "Fractions",
            "content": notes["notes_markdown"],
            "format": "md",
        },
    )
    assert created.status_code == 200
    assert created.json()["path"] == "fractions.md"
    assert created.json()["verified"] is True

    experiment = owner.post(
        "/tutor",
        json={"text": "Illustrative experiment about plant growth"},
    ).json()
    assert experiment["experiment_performed"] is False
    assert "not performed" in experiment["answer"]

    code = owner.post("/tutor", json={"text": "Solve a python function"}).json()
    assert code["executed"] is False
    assert "Nothing was executed" in code["answer"]


def test_tutor_rejects_fabricated_references_and_marks_expert_subjects(clients):
    owner, user, _app = clients
    fabricated = owner.post(
        "/tutor",
        json={"text": "Explain according to Journal of Fabricated Studies"},
    ).json()
    assert fabricated["fabricated_reference_rejected"] is True
    assert fabricated["citations"] == []

    missing = owner.post(
        "/tutor",
        json={"text": "Explain according to an unnamed paper"},
    ).json()
    assert missing["citations"] == []
    assert "no opened source" in missing["answer"]

    research = owner.post(
        "/research/query",
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    cited = owner.post(
        "/tutor",
        json={
            "text": "Explain according to the opened study",
            "research_id": research["research_id"],
        },
    ).json()
    assert cited["citations"]
    assert all(url.startswith("https://") for url in cited["citations"])
    foreign = user.post(
        "/tutor",
        json={
            "text": "Explain according to the opened study",
            "research_id": research["research_id"],
        },
    )
    assert foreign.status_code in {403, 404}

    review = owner.post(
        "/tutor/review",
        json={"subjects": ["mathematics", "programming", "medicine", "history", "law"]},
    ).json()
    by_subject = {item["subject"]: item for item in review["reviews"]}
    assert by_subject["mathematics"]["expert_verification_required"] is False
    assert by_subject["medicine"]["expert_verification_required"] is True
    assert by_subject["history"]["expert_verification_required"] is True
    assert by_subject["law"]["expert_verification_required"] is True
    assert by_subject["programming"]["expert_verification_required"] is True
    assert review["curriculum_guessed"] is False
