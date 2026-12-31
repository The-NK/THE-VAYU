"""Personal notes workflow: isolation, citations, revisions and write policy."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_B_KEY = "B" * 36
USER_C_KEY = "C" * 36


def _make_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY},user_c:{USER_C_KEY}")
    cfg = VayuConfig(
        env="development",
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        cors_origins=("http://localhost:8080",),
    )
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _grant_notes(client: TestClient, owner: dict[str, str], account_id: str | None = None) -> None:
    body = {"granted": True}
    if account_id:
        body["account_id"] = account_id
    granted = client.patch("/permissions/files.sandbox", headers=owner, json=body)
    assert granted.status_code == 200


def test_notes_policy_idempotency_revision_and_isolation(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    user_c = _pair(client, USER_C_KEY)

    denied = client.post(
        "/notes", headers=user_b, json={"title": "Lab", "content": "denied marker"}
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "permission_required"
    assert client.get("/notes", headers=user_b).json() == []
    assert app.state.vayu.notes_store.list_notes(account_id="user_b") == []

    _grant_notes(client, owner)
    _grant_notes(client, owner, "user_b")
    _grant_notes(client, owner, "user_c")
    first = client.post(
        "/notes",
        headers={**user_b, "Idempotency-Key": "lab-once"},
        json={"title": "Lab", "content": "Sample 7 used 12 mL"},
    )
    replay = client.post(
        "/notes",
        headers={**user_b, "Idempotency-Key": "lab-once"},
        json={"title": "Lab", "content": "Sample 7 used 12 mL"},
    )
    assert first.status_code == 200
    assert replay.status_code == 200
    assert first.json()["note_id"] == replay.json()["note_id"]
    assert first.json()["revision"] == 1
    reused = client.post(
        "/notes",
        headers={**user_b, "Idempotency-Key": "lab-once"},
        json={"title": "Lab", "content": "different"},
    )
    assert reused.status_code == 409

    second = client.post(
        "/notes", headers=user_b, json={"title": "Lab", "content": "Sample 8 used 50 mL"}
    )
    foreign = client.post(
        "/notes",
        headers=user_c,
        json={"title": "Lab", "content": "PRIVATE-MARKER-C 12 mL"},
    )
    assert second.status_code == 200 and foreign.status_code == 200
    note_12 = first.json()
    note_50 = second.json()
    note_c = foreign.json()

    search_b = client.get("/notes?q=12 mL", headers=user_b).json()
    search_c = client.get("/notes?q=12 mL", headers=user_c).json()
    assert [row["note_id"] for row in search_b] == [note_12["note_id"]]
    assert [row["note_id"] for row in search_c] == [note_c["note_id"]]
    assert "PRIVATE-MARKER-C" not in str(search_b)
    telugu = client.post(
        "/notes",
        headers=user_b,
        json={"title": "ప్రయోగం", "content": "నమూనా 12 mL తెలుగు"},
    ).json()
    telugu_hits = client.get("/notes?q=తెలుగు", headers=user_b).json()
    assert [row["note_id"] for row in telugu_hits] == [telugu["note_id"]]
    assert client.get("/notes?q=తెలుగు", headers=user_c).json() == []

    missing = client.get("/notes/note_missing", headers=user_c)
    stolen = client.get(f"/notes/{note_12['note_id']}", headers=user_c)
    assert missing.status_code == 404 and stolen.status_code == 404
    assert missing.json()["detail"] == stolen.json()["detail"]

    stale = client.patch(
        f"/notes/{note_12['note_id']}",
        headers=user_b,
        json={"content": "Sample 7 used 15 mL", "expected_revision": 99},
    )
    current = client.get(f"/notes/{note_12['note_id']}", headers=user_b).json()
    assert stale.status_code == 409
    assert current["content"] == "Sample 7 used 12 mL"
    assert current["revision"] == 1

    edited = client.patch(
        f"/notes/{note_12['note_id']}",
        headers=user_b,
        json={"content": "Sample 7 used 12 mL", "expected_revision": 1},
    )
    assert edited.status_code == 200
    assert edited.json()["revision"] == 2

    listed_c_before = client.get("/notes", headers=user_c).json()
    deleted = client.delete(f"/notes/{telugu['note_id']}", headers=user_b)
    assert deleted.status_code == 200
    assert client.get(f"/notes/{telugu['note_id']}", headers=user_b).status_code == 404
    assert client.get("/notes?q=తెలుగు", headers=user_b).json() == []
    assert client.get("/notes", headers=user_c).json() == listed_c_before
    assert len(app.state.vayu.notes_store.list_notes(account_id="user_b")) == 2
    assert app.state.vayu.notes_store.get_note(note_c["note_id"], account_id="user_c")[
        "content"
    ] == "PRIVATE-MARKER-C 12 mL"
    _ = note_50


def test_notes_ask_follow_up_ambiguity_and_stale_approval(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    user_c = _pair(client, USER_C_KEY)
    _grant_notes(client, owner, "user_b")
    _grant_notes(client, owner, "user_c")

    note_12 = client.post(
        "/notes", headers=user_b, json={"title": "Lab", "content": "Sample 7 used 12 mL"}
    ).json()
    note_50 = client.post(
        "/notes", headers=user_b, json={"title": "Lab", "content": "Sample 8 used 50 mL"}
    ).json()
    client.post(
        "/notes",
        headers=user_c,
        json={"title": "Lab", "content": "PRIVATE-MARKER-C 12 mL"},
    )

    ask = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": "Which note says 12 mL?",
            "mode": "ask",
            "session_id": "notes1",
            "device": "desktop",
        },
    ).json()
    assert ask["status"] == "completed"
    cite = ask["context_snapshot"]["note_citation"]
    assert cite["note_id"] == note_12["note_id"]
    assert cite["revision"] == 1
    assert "PRIVATE-MARKER-C" not in ask["summary"]
    resolved = client.get(f"/notes/{cite['note_id']}", headers=user_b).json()
    assert resolved["revision"] == cite["revision"]
    assert "12 mL" in resolved["content"]

    follow = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": "that same sample",
            "mode": "ask",
            "session_id": "notes1",
            "device": "desktop",
        },
    ).json()
    assert follow["context_snapshot"]["note_citation"]["note_id"] == note_12["note_id"]
    assert follow["context_snapshot"]["note_citation"]["revision"] == 1

    ambiguous = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": "Change Lab to 15 mL",
            "mode": "plan",
            "session_id": "notes1",
            "device": "desktop",
        },
    ).json()
    assert ambiguous["steps"][0]["proposal"]["action_type"] == "clarify_personal_note"
    assert note_12["note_id"] in ambiguous["summary"]
    assert note_50["note_id"] in ambiguous["summary"]
    still = client.get("/notes", headers=user_b).json()
    assert {row["content"] for row in still} == {
        "Sample 7 used 12 mL",
        "Sample 8 used 50 mL",
    }

    client.patch(
        f"/notes/{note_50['note_id']}",
        headers=user_b,
        json={"tags": ["reordered"], "expected_revision": 1},
    )
    selected = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": f"select {note_12['note_id']}",
            "mode": "ask",
            "session_id": "notes1",
            "device": "desktop",
        },
    ).json()
    assert selected["context_snapshot"]["note_citation"]["note_id"] == note_12["note_id"]

    planned = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": f"Change {note_12['note_id']} to Sample 7 used 15 mL",
            "mode": "agent",
            "session_id": "notes1",
            "device": "desktop",
        },
    ).json()
    assert planned["status"] == "awaiting_confirmation"
    client.patch(
        f"/notes/{note_12['note_id']}",
        headers=user_b,
        json={"content": "Sample 7 used 12 mL edited", "expected_revision": 1},
    )
    confirmed = client.post(
        f"/tasks/{planned['task_id']}/confirm",
        headers=user_b,
        json={"approved": True, "device": "desktop"},
    ).json()
    after = client.get(f"/notes/{note_12['note_id']}", headers=user_b).json()
    assert confirmed["status"] == "failed"
    assert after["content"] == "Sample 7 used 12 mL edited"
    assert after["revision"] == 2
    assert app.state.vayu.notes_store.get_note(note_50["note_id"], account_id="user_b")[
        "content"
    ] == "Sample 8 used 50 mL"

    foreign_task = client.get(f"/tasks/{ask['task_id']}", headers=user_c)
    missing_task = client.get("/tasks/tsk_missing", headers=user_c)
    assert foreign_task.status_code == 404
    assert missing_task.status_code == 404
    history_c = client.get("/tasks", headers=user_c).json()
    assert all(item.get("account_id") != "user_b" for item in history_c)
    assert "12 mL" not in str(history_c)
    memory_c = client.get("/memory", headers=user_c).json()
    assert "Sample 7" not in str(memory_c)
    audit = client.get("/audit", headers=owner).json()
    assert "PRIVATE-MARKER-C" not in str(audit)


def test_notes_stop_after_save_and_resume_without_duplicate(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    _grant_notes(client, owner, "user_b")
    saved = client.post(
        "/notes",
        headers=user_b,
        json={"title": "Lab", "content": "Sample 7 used 12 mL", "idempotency_key": "save-1"},
    ).json()
    planned = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": f"Change {saved['note_id']} to Sample 7 used 15 mL",
            "mode": "agent",
            "session_id": "notes-stop",
            "device": "desktop",
        },
    ).json()
    assert planned["status"] == "awaiting_confirmation"
    cancelled = client.post(
        f"/tasks/{planned['task_id']}/cancel",
        headers=user_b,
    ).json()
    assert cancelled["status"] == "cancelled"
    unchanged = client.get(f"/notes/{saved['note_id']}", headers=user_b).json()
    assert unchanged["content"] == "Sample 7 used 12 mL"
    assert unchanged["revision"] == 1

    restarted = TestClient(create_app(app.state.vayu.config))
    resumed = _pair(restarted, USER_B_KEY)
    again = restarted.post(
        "/notes",
        headers=resumed,
        json={"title": "Lab", "content": "Sample 7 used 12 mL", "idempotency_key": "save-1"},
    ).json()
    assert again["note_id"] == saved["note_id"]
    listed = restarted.get("/notes", headers=resumed).json()
    assert len([row for row in listed if row["note_id"] == saved["note_id"]]) == 1
    ask = restarted.post(
        "/commands",
        headers=resumed,
        json={
            "text": "Which note says 12 mL?",
            "mode": "ask",
            "session_id": "notes-resume",
            "device": "desktop",
        },
    ).json()
    assert ask["context_snapshot"]["note_citation"]["note_id"] == saved["note_id"]


def test_calc_follow_up_and_conflict_quotes_both_sources(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    user_b = _pair(client, USER_B_KEY)
    first = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": "calculate 2 + 2",
            "mode": "ask",
            "session_id": "calc1",
            "device": "desktop",
        },
    ).json()
    assert first["status"] == "completed"
    assert "4" in first["summary"]
    follow = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": "add 2 to that",
            "mode": "ask",
            "session_id": "calc1",
            "device": "desktop",
        },
    ).json()
    assert follow["status"] == "completed"
    assert "6" in follow["summary"]
    other = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": "add 2 to that",
            "mode": "ask",
            "session_id": "calc-other",
            "device": "desktop",
        },
    ).json()
    assert "6" not in other["summary"]

    conflict = client.post(
        "/research/query",
        headers=user_b,
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    assert conflict["conflict_detected"] is True
    answer = conflict["answer"]["text"]
    assert "2024" in answer and "2025" in answer
    assert "120" in answer and "145" in answer
    assert "Source A" in answer and "Source B" in answer
