"""Retained denominators, owner boundary, and conversation scope."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

DOCS = Path(__file__).resolve().parents[2] / "docs"
OWNER_KEY = "Y" * 36
USER_KEY = "Z" * 36


def _module(identifier: str) -> int:
    return int(identifier[1:].split(".", 1)[0])


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    owner = TestClient(app)
    user = TestClient(app)
    _pair(owner, OWNER_KEY)
    _pair(user, USER_KEY)
    owner.patch("/permissions/files.sandbox", json={"granted": True})
    return owner, user


def test_prior_denominators_stay_separately_traceable():
    contract = (DOCS / "contract.txt").read_text(encoding="utf-8")
    trace = (DOCS / "traceability.md").read_text(encoding="utf-8")
    acceptance = (DOCS / "acceptance-matrix.md").read_text(encoding="utf-8")
    requirements = set(re.findall(r"^(R\d+\.\d+) ", contract, re.MULTILINE))
    traced = set(re.findall(r"^\| (R\d+\.\d+) ", trace, re.MULTILINE))
    scenarios = set(re.findall(r"^(AT-\d+):", contract, re.MULTILINE))
    accepted = set(re.findall(r"^\| (AT-\d+) ", acceptance, re.MULTILINE))
    assert sum(1 for item in requirements if _module(item) <= 52) == 468
    assert sum(1 for item in requirements if 53 <= _module(item) <= 76) == 216
    assert sum(1 for item in requirements if _module(item) <= 95) == 855
    assert sum(1 for item in traced if _module(item) <= 52) == 468
    assert sum(1 for item in traced if 53 <= _module(item) <= 76) == 216
    assert sum(1 for item in traced if _module(item) <= 95) == 855
    assert sum(1 for item in scenarios if int(item[3:]) <= 102) == 102
    assert sum(1 for item in scenarios if 103 <= int(item[3:]) <= 163) == 61
    assert sum(1 for item in scenarios if int(item[3:]) <= 214) == 214
    assert sum(1 for item in accepted if int(item[3:]) <= 102) == 102
    assert sum(1 for item in accepted if 103 <= int(item[3:]) <= 163) == 61
    assert sum(1 for item in accepted if int(item[3:]) <= 214) == 214
    assert "Original Diamond Elite (`R01.01`–`R52.09`)** | 468" in trace
    assert "Supreme Addendum (`R53.01`–`R76.09`)** | 216" in trace
    assert "Original Diamond Elite (`AT-001`–`AT-102`)** | 102" in acceptance
    assert "Supreme Addendum (`AT-103`–`AT-163`)** | 61" in acceptance
    handoff = (DOCS.parent / "HANDOFF.md").read_text(encoding="utf-8")
    progress = (DOCS / "parallel" / "intelligence-progress.md").read_text(encoding="utf-8")
    assert "NOT READY" in handoff
    assert "NOT READY" in progress


def test_owner_boundary_and_capability_claims(world):
    owner, user = world
    caps = owner.get("/capabilities").json()
    assert caps["omnipotent"] is False
    assert {item["id"] for item in caps["tools"]} >= {"files.sandbox", "calendar.events"}
    assert owner.get("/owner/credentials").status_code == 200
    assert user.get("/owner/credentials").status_code == 403


def test_conversation_ids_followups_and_new_topic(world):
    owner, user = world
    created = owner.post("/conversations", json={"title": "Lab thread", "folder": "science"}).json()
    again = owner.get("/conversations").json()
    assert created["conversation_id"].startswith("conv_")
    assert any(item["conversation_id"] == created["conversation_id"] for item in again)
    assert user.get("/conversations").json() == []

    first = owner.post(
        "/commands",
        json={"text": "calculate 4 + 1", "mode": "ask", "session_id": "scope_a"},
    ).json()
    assert first["summary"] == "4 + 1 = 5"
    follow = owner.post(
        "/commands",
        json={"text": "add 2 to that", "mode": "ask", "session_id": "scope_a"},
    ).json()
    assert follow["summary"] == "5 + 2 = 7"
    other = owner.post(
        "/commands",
        json={"text": "add 2 to that", "mode": "ask", "session_id": "scope_b"},
    ).json()
    assert "7" not in other["summary"]
    assert "Nothing ran" in other["summary"] or "Which earlier" in other["summary"]

    owner.post(
        "/commands",
        json={"text": "calculate 8 + 1", "mode": "ask", "session_id": "scope_a"},
    )
    reset = owner.post(
        "/commands",
        json={"text": "New topic", "mode": "ask", "session_id": "scope_a"},
    ).json()
    assert reset["status"] == "completed"
    carried = owner.post(
        "/commands",
        json={"text": "add 2 to that", "mode": "ask", "session_id": "scope_a"},
    ).json()
    assert "11" not in carried["summary"]
    assert "Nothing ran" in carried["summary"] or "Which earlier" in carried["summary"]

    owner.post("/notes", json={"title": "Private", "content": "private marker 42"})
    read = owner.post(
        "/commands",
        json={"text": "Which note says private marker 42?", "mode": "ask", "session_id": "scope_note"},
    ).json()
    assert "private marker 42" in read["summary"]
    owner.post(
        "/commands",
        json={"text": "New topic", "mode": "ask", "session_id": "scope_note"},
    )
    follow_note = owner.post(
        "/commands",
        json={"text": "that note", "mode": "ask", "session_id": "scope_note"},
    ).json()
    assert "private marker 42" not in follow_note["summary"]
