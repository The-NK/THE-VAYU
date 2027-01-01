"""Backend check that notes and waiting tasks survive a controlled restart."""

from __future__ import annotations

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Z" * 36
USER_B_KEY = "1" * 36


def test_ce115_restart_keeps_one_updated_note_and_the_waiting_task(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    client.patch("/permissions/apps.messaging", headers=owner, json={"granted": True})
    note = client.post(
        "/notes", headers=owner, json={"title": "Restart", "content": "before"}
    ).json()
    pending = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert pending["status"] == "awaiting_confirmation"
    restarted = TestClient(create_app(cfg))
    headers = {
        "Authorization": "Bearer "
        + restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    updated = restarted.patch(
        f"/notes/{note['note_id']}",
        headers=headers,
        json={"content": "after", "expected_revision": note["revision"]},
    )
    assert updated.status_code == 200, updated.text
    notes = restarted.get("/notes", headers=headers).json()
    assert len(notes) == 1
    assert notes[0]["content"] == "after"
    task = restarted.get(f"/tasks/{pending['task_id']}", headers=headers).json()
    assert task["status"] == "awaiting_confirmation"
    assert restarted.app.state.vayu.tools.sent_messages == []
    other = {
        "Authorization": "Bearer "
        + restarted.post("/pair", headers={"Authorization": f"Bearer {USER_B_KEY}"}).json()["token"]
    }
    assert restarted.get("/notes", headers=other).json() == []
    assert restarted.get(f"/notes/{note['note_id']}", headers=other).status_code == 404
