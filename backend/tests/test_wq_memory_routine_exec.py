"""Routine scope and selected memory deletion checks for WQ-289, WQ-292, WQ-297, and WQ-300."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "M" * 36
USER_B_KEY = "N" * 36


def _client(tmp_path: Path, monkeypatch) -> tuple[TestClient, dict[str, str], dict[str, str]]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    client = TestClient(
        create_app(
            VayuConfig(
                data_dir=tmp_path / "data",
                encryption_key=Fernet.generate_key().decode("ascii"),
            )
        )
    )
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    other = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_B_KEY}"}).json()["token"]
    }
    return client, owner, other


def test_wq289_routine_stays_on_the_owner_account_and_stops_when_paused(tmp_path, monkeypatch):
    client, owner, other = _client(tmp_path, monkeypatch)
    created = client.post(
        "/routines",
        headers=owner,
        json={
            "name": "Local summary",
            "trigger": "daily 08:30",
            "command_template": "List reminders",
        },
    )
    assert created.status_code == 200, created.text
    routine_id = created.json()["routine_id"]
    assert created.json()["status"] == "active"
    assert created.json()["command_template"] == "List reminders"
    listed = client.get("/routines", headers=owner).json()
    assert [item["routine_id"] for item in listed] == [routine_id]
    assert client.get("/routines", headers=other).json() == []
    paused = client.patch(
        f"/routines/{routine_id}",
        headers=owner,
        json={"status": "paused"},
    )
    assert paused.status_code == 200, paused.text
    assert paused.json()["status"] == "paused"
    stored = client.get("/routines", headers=owner).json()
    assert stored[0]["status"] == "paused"
    assert stored[0]["account_id"] == "owner"


def test_wq292_other_account_cannot_change_or_delete_the_routine(tmp_path, monkeypatch):
    client, owner, other = _client(tmp_path, monkeypatch)
    created = client.post(
        "/routines",
        headers=owner,
        json={
            "name": "Scoped routine",
            "trigger": "daily 09:00",
            "command_template": "List reminders",
        },
    ).json()
    routine_id = created["routine_id"]
    denied = client.patch(
        f"/routines/{routine_id}",
        headers=other,
        json={"status": "paused"},
    )
    assert denied.status_code == 404
    removed = client.delete(f"/routines/{routine_id}", headers=other)
    assert removed.status_code == 200
    assert removed.json()["deleted"] is False
    kept = client.get("/routines", headers=owner).json()
    assert len(kept) == 1
    assert kept[0]["status"] == "active"
    assert kept[0]["routine_id"] == routine_id


def test_wq290_routine_preview_creates_nothing(tmp_path, monkeypatch):
    client, owner, _other = _client(tmp_path, monkeypatch)
    preview = client.post(
        "/routines/preview",
        headers=owner,
        json={
            "name": "Local summary",
            "trigger": "daily 08:30",
            "command_template": "List reminders",
        },
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["preview"] is True
    assert body["mutated"] is False
    assert body["cadence"] == "daily 08:30"
    assert body["scope"] == "List reminders"
    assert body["stop_condition"] == "pause or cancel before the next run"
    assert body["enable_after_consent"] is True
    assert body["claims_running"] is False
    assert client.get("/routines", headers=owner).json() == []


def test_wq298_memory_preview_leaves_the_selected_entry_unchanged(tmp_path, monkeypatch):
    client, owner, other = _client(tmp_path, monkeypatch)
    saved = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "tone", "value": "plain", "purpose": "answer_tone"},
    )
    assert saved.status_code == 200, saved.text
    preview = client.post(
        "/memory/preview",
        headers=owner,
        json={"key": "tone", "action": "delete"},
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["preview"] is True
    assert body["mutated"] is False
    assert body["claims_completed"] is False
    assert body["current_value"] == "plain"
    kept = client.get("/memory", headers=owner).json()
    assert any(item["key"] == "tone" and item["value"] == "plain" for item in kept["preferences"])
    hidden = client.post(
        "/memory/preview",
        headers=other,
        json={"key": "tone", "action": "review"},
    )
    assert hidden.status_code == 200, hidden.text
    assert hidden.json()["current_value"] is None
    assert "plain" not in hidden.text


def test_wq297_selected_memory_entry_is_corrected_and_deleted(tmp_path, monkeypatch):
    client, owner, other = _client(tmp_path, monkeypatch)
    first = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "detail", "value": "short", "purpose": "answer_detail"},
    )
    second = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "tone", "value": "plain", "purpose": "answer_tone"},
    )
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    corrected = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "detail", "value": "detailed", "purpose": "answer_detail"},
    )
    assert corrected.status_code == 200, corrected.text
    reviewed = client.get("/memory", headers=owner).json()
    values = {item["key"]: item["value"] for item in reviewed["preferences"]}
    assert values["detail"] == "detailed"
    assert values["tone"] == "plain"
    exported = client.get("/memory/export", headers=owner).json()
    assert any(item["key"] == "tone" for item in exported["preferences"])
    deleted = client.delete("/memory/preferences/tone", headers=owner)
    assert deleted.status_code == 200, deleted.text
    after = client.get("/memory", headers=owner).json()
    keys = {item["key"] for item in after["preferences"]}
    assert "tone" not in keys
    assert "detail" in keys
    disabled = client.patch("/memory/settings", headers=owner, json={"enabled": False})
    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["memory_enabled"] is False
    blocked = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "extra", "value": "no", "purpose": "blocked"},
    )
    assert blocked.status_code == 403
    retained = client.get("/memory", headers=owner).json()
    assert retained["memory_enabled"] is False
    assert {item["key"] for item in retained["preferences"]} == {"detail"}
    assert client.get("/memory", headers=other).json()["preferences"] == []


def test_wq300_other_account_cannot_delete_owner_memory(tmp_path, monkeypatch):
    client, owner, other = _client(tmp_path, monkeypatch)
    saved = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "detail", "value": "short", "purpose": "answer_detail"},
    )
    assert saved.status_code == 200, saved.text
    denied = client.delete("/memory/preferences/detail", headers=other)
    assert denied.status_code == 404
    kept = client.get("/memory", headers=owner).json()
    assert any(item["key"] == "detail" and item["value"] == "short" for item in kept["preferences"])
    assert client.get("/memory", headers=other).json()["preferences"] == []
