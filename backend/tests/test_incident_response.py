"""Incident fixtures for revoke, replay, unsafe config and held backups."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "I" * 36
SECRET = "sk-incident-secret-7788"
NOTE = "Private incident note body"


def _pair(client: TestClient) -> str:
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return token


def test_incident_revoke_replay_config_and_held_backup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(env="development", data_dir=tmp_path / "data", encryption_key=key)
    app = create_app(cfg)
    owner = TestClient(app)
    other = TestClient(app)
    token = _pair(owner)
    _pair(other)

    caller_id = owner.get("/session/me").json()["device_id"]
    other_id = other.get("/session/me").json()["device_id"]
    assert caller_id != other_id
    assert owner.delete(f"/devices/{other_id}").status_code == 200
    assert other.get("/notes").status_code == 401
    assert owner.get("/notes").status_code == 200
    audit_blob = json.dumps(owner.get("/audit").json())
    assert token not in audit_blob
    assert SECRET not in audit_blob

    assert owner.post("/owner/reauth", json={"pairing_key": OWNER_KEY}).status_code == 200
    created = owner.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "incident", "secret_value": SECRET},
    )
    assert created.status_code == 200
    credential_id = created.json()["credential_id"]
    revoked = owner.patch(
        f"/owner/credentials/{credential_id}/status",
        json={"status": "revoked", "expected_version": created.json()["version"]},
    )
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"
    assert SECRET not in json.dumps(revoked.json())
    listed = owner.get("/owner/credentials").json()
    assert SECRET not in json.dumps(listed)
    checked = owner.post(f"/owner/credentials/{credential_id}/test", json={"simulated_status": 200})
    assert checked.status_code == 200
    assert checked.json()["ok"] is False
    assert checked.json()["status"] == "revoked"
    assert SECRET not in checked.text

    owner.patch("/permissions/files.sandbox", json={"granted": True})
    note = owner.post("/notes", json={"title": "Incident", "content": NOTE})
    assert note.status_code == 200
    diag = owner.get("/diagnostics")
    assert diag.status_code == 200
    blob = diag.text + json.dumps(owner.get("/audit").json()) + json.dumps(owner.get("/owner/audit").json())
    assert SECRET not in blob
    assert NOTE not in blob
    assert OWNER_KEY not in blob

    owner.post(
        "/schedules",
        json={
            "title": "Keep",
            "timezone": "UTC",
            "interval_minutes": 30,
            "start_at_utc": "2026-12-30T10:00:00+00:00",
        },
    )
    before = owner.get("/schedules").json()
    assert owner.post("/owner/reauth", json={"pairing_key": OWNER_KEY}).status_code == 200
    backup = owner.post("/state/backup").json()
    rejected = owner.post("/state/restore", json={"backup_blob": backup["backup_blob"], "sha256": "00" * 32})
    assert rejected.status_code == 422
    assert owner.get("/schedules").json() == before

    app.state.backup_hold = True
    held = owner.post("/state/backup")
    assert held.status_code == 409
    assert held.json()["detail"] == "backup_held_for_review"
    app.state.backup_hold = False
    assert owner.post("/state/backup").status_code == 200

    checkpoint = cfg.data_dir / "state_checkpoint.enc"
    owner.post("/commands", json={"text": "List events", "mode": "plan"})
    assert checkpoint.exists()
    damaged = b"not-a-checkpoint"
    checkpoint.write_bytes(damaged)
    restarted = TestClient(create_app(cfg))
    assert restarted.get("/ready").json()["checkpoint_ok"] is False
    blocked = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert blocked.status_code == 503
    assert checkpoint.read_bytes() == damaged

    replay_app = create_app(VayuConfig(data_dir=tmp_path / "replay", encryption_key=key))
    replay_app.state.vayu.sqlite.consume_approval_atomic(
        approval_id="apr_incident", task_id="tsk_incident", payload_digest="digest"
    )
    with pytest.raises(ValueError, match="approval_already_consumed"):
        replay_app.state.vayu.sqlite.consume_approval_atomic(
            approval_id="apr_incident", task_id="tsk_incident", payload_digest="digest"
        )

    monkeypatch.setenv("VAYU_PORT", "not-a-port")
    with pytest.raises(ValueError, match="VAYU_PORT must be an integer"):
        VayuConfig.from_env(tmp_path / "cfg")
    monkeypatch.setenv("VAYU_PORT", "8420")
    monkeypatch.setenv("VAYU_ENCRYPTION_KEY", "short-invalid-key")
    with pytest.raises(ValueError, match="VAYU_ENCRYPTION_KEY must be a Fernet key") as caught:
        VayuConfig.from_env(tmp_path / "cfg")
    assert "short-invalid-key" not in str(caught.value)
    monkeypatch.delenv("VAYU_ENCRYPTION_KEY")
    monkeypatch.setenv("VAYU_ENV", "lab")
    with pytest.raises(ValueError, match="VAYU_ENV must be development"):
        VayuConfig.from_env(tmp_path / "cfg")
