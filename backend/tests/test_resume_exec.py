"""Resume keeps an unapproved external action waiting for approval."""

from __future__ import annotations

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "R" * 36
USER_KEY = "S" * 36


def test_exec340_resume_keeps_approval_and_does_not_send(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    client.patch("/permissions/apps.messaging", json={"granted": True})
    pending = client.post(
        "/commands",
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert pending["status"] == "awaiting_confirmation"
    approval_id = pending["approval_id"]
    restarted = TestClient(create_app(cfg))
    token2 = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    restarted.headers["Authorization"] = f"Bearer {token2}"
    resumed = restarted.post(f"/tasks/{pending['task_id']}/resume")
    assert resumed.status_code == 200, resumed.text
    body = resumed.json()
    assert body["status"] == "awaiting_confirmation"
    assert body["approval_id"] == approval_id
    assert restarted.app.state.vayu.tools.sent_messages == []
    stored = restarted.get(f"/tasks/{pending['task_id']}").json()
    assert stored["status"] == "awaiting_confirmation"
    other = TestClient(restarted.app)
    other_token = other.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    foreign = other.post(
        f"/tasks/{pending['task_id']}/resume",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert foreign.status_code == 404
    assert restarted.app.state.vayu.tools.sent_messages == []
