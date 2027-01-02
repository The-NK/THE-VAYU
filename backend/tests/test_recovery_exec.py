"""Backup, session, and upload checks for EXEC-259 through EXEC-272."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import zipfile
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "H" * 36
USER_B_KEY = "I" * 36
SECRET = "sk-backup-fixture-8841"


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str = "data"):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(data_dir=tmp_path / name, encryption_key=key)
    app = create_app(cfg)
    return cfg, app, TestClient(app), key


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _grant_notes(client: TestClient, headers: dict[str, str]) -> None:
    granted = client.patch(
        "/permissions/files.sandbox",
        headers=headers,
        json={"granted": True},
    )
    assert granted.status_code == 200, granted.text


def _seed(client: TestClient, headers: dict[str, str]) -> tuple[dict, dict]:
    _grant_notes(client, headers)
    created = client.post(
        "/notes",
        headers=headers,
        json={"title": "Backup note", "content": "note-roundtrip-body"},
    )
    assert created.status_code == 200, created.text
    note = created.json()
    task = client.post(
        "/commands",
        headers=headers,
        json={"text": "calculate 5 + 5", "mode": "agent"},
    ).json()
    client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "Backup slot",
            "timezone": "UTC",
            "interval_minutes": 30,
            "start_at_utc": "2032-02-10T10:00:00+00:00",
        },
    )
    return note, task


def test_exec259_disposable_restore_matches_notes_and_tasks(tmp_path, monkeypatch):
    cfg, _, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    note, task = _seed(client, owner)
    backup = client.post("/state/backup", headers=owner).json()
    isolated = TestClient(
        create_app(VayuConfig(data_dir=tmp_path / "isolated", encryption_key=key))
    )
    restored_owner = _pair(isolated, OWNER_KEY)
    restored = isolated.post(
        "/state/restore",
        headers=restored_owner,
        json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]},
    )
    assert restored.status_code == 200, restored.text
    notes = isolated.get("/notes", headers=restored_owner).json()
    assert any(item["note_id"] == note["note_id"] and item["content"] == "note-roundtrip-body" for item in notes)
    stored = isolated.get(f"/tasks/{task['task_id']}", headers=restored_owner).json()
    assert stored["status"] == task["status"]
    assert stored["summary"] == task["summary"]
    assert cfg.data_dir.exists()


def test_exec260_wrong_key_restore_leaves_current_state(tmp_path, monkeypatch):
    _, _, client, _ = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    _seed(client, owner)
    foreign = Fernet(Fernet.generate_key()).encrypt(
        b'{"schema_version":3,"schedules":[],"contains_secrets":false}'
    ).decode("ascii")
    rejected = client.post(
        "/state/restore",
        headers=owner,
        json={"backup_blob": foreign, "sha256": "ab" * 32},
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] == "invalid_backup_token"
    titles = [row["title"] for row in client.get("/schedules", headers=owner).json()]
    assert titles == ["Backup slot"]


def test_exec261_flipped_backup_byte_fails_before_mutation(tmp_path, monkeypatch):
    _, _, client, _ = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    _seed(client, owner)
    backup = client.post("/state/backup", headers=owner).json()
    blob = backup["backup_blob"]
    index = max(10, len(blob) // 2)
    flipped = blob[:index] + ("A" if blob[index] != "A" else "B") + blob[index + 1 :]
    assert flipped != blob
    rejected = client.post(
        "/state/restore",
        headers=owner,
        json={"backup_blob": flipped, "sha256": backup["sha256"]},
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] == "invalid_backup_token"
    assert [row["title"] for row in client.get("/schedules", headers=owner).json()] == ["Backup slot"]


def test_exec262_unsupported_schema_is_explained_and_original_kept(tmp_path, monkeypatch):
    _, _, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    _seed(client, owner)
    raw = json.dumps({"schema_version": 99, "schedules": [], "contains_secrets": False}, sort_keys=True).encode()
    blob = Fernet(key.encode("ascii")).encrypt(raw).decode("ascii")
    rejected = client.post(
        "/state/restore",
        headers=owner,
        json={"backup_blob": blob, "sha256": hashlib.sha256(raw).hexdigest()},
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] == "unsupported_backup_schema"
    assert [row["title"] for row in client.get("/schedules", headers=owner).json()] == ["Backup slot"]
    assert client.get("/notes", headers=owner).json()[0]["content"] == "note-roundtrip-body"


def test_exec263_backup_does_not_expose_vault_secret(tmp_path, monkeypatch):
    _, _, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    stored = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "custom", "label": "fixture", "secret_value": SECRET},
    )
    assert stored.status_code == 200, stored.text
    backup = client.post("/state/backup", headers=owner).json()
    assert SECRET not in json.dumps(backup)
    raw = Fernet(key.encode("ascii")).decrypt(backup["backup_blob"].encode("ascii"))
    assert SECRET.encode("ascii") not in raw
    assert backup["contains_secrets"] is False


def test_exec264_interrupted_restore_keeps_previous_schedule(tmp_path, monkeypatch):
    cfg, app, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    _seed(client, owner)
    backup = client.post("/state/backup", headers=owner).json()
    raw = Fernet(key.encode("ascii")).decrypt(backup["backup_blob"].encode("ascii"))
    payload = json.loads(raw)
    payload["schedules"].append(
        {
            **payload["schedules"][0],
            "schedule_id": "sch_interrupt01",
            "title": "Should roll back",
        }
    )
    encoded = json.dumps(payload, sort_keys=True).encode()
    blob = Fernet(key.encode("ascii")).encrypt(encoded).decode("ascii")

    real_connect = app.state.vayu.sqlite._connect
    calls = {"n": 0}

    class FlakyConnection:
        def __init__(self, conn):
            self._conn = conn

        def execute(self, sql, params=()):
            if isinstance(sql, str) and sql.strip().startswith("INSERT OR IGNORE INTO schedules"):
                calls["n"] += 1
                if calls["n"] >= 2:
                    raise RuntimeError("injected_restore_failure")
            return self._conn.execute(sql, params)

        def __getattr__(self, name):
            return getattr(self._conn, name)

    def flaky_connect():
        return FlakyConnection(real_connect())

    monkeypatch.setattr(app.state.vayu.sqlite, "_connect", flaky_connect)
    failed = client.post(
        "/state/restore",
        headers=owner,
        json={"backup_blob": blob, "sha256": hashlib.sha256(encoded).hexdigest()},
    )
    assert failed.status_code == 422
    assert failed.json()["detail"] == "restore_interrupted"
    monkeypatch.setattr(app.state.vayu.sqlite, "_connect", real_connect)
    restarted = TestClient(create_app(cfg))
    again = _pair(restarted, OWNER_KEY)
    titles = [row["title"] for row in restarted.get("/schedules", headers=again).json()]
    assert titles == ["Backup slot"]
    assert "Should roll back" not in titles


def test_exec265_public_register_cannot_assign_owner(tmp_path, monkeypatch):
    _, _, client, _ = _make(tmp_path, monkeypatch)
    denied = client.post("/auth/register", json={"role": "owner", "is_owner": True})
    assert denied.status_code == 403
    assert denied.json()["detail"] == "public_owner_bootstrap_forbidden"


def test_exec266_foreign_task_read_and_cancel_are_denied(tmp_path, monkeypatch):
    _, _, client, _ = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user = _pair(client, USER_B_KEY)
    task = client.post(
        "/commands",
        headers=owner,
        json={"text": "calculate 8 + 1", "mode": "agent"},
    ).json()
    read = client.get(f"/tasks/{task['task_id']}", headers=user)
    cancel = client.post(f"/tasks/{task['task_id']}/cancel", headers=user)
    assert read.status_code == 404
    assert cancel.status_code == 404
    assert "9" not in read.text
    assert client.get(f"/tasks/{task['task_id']}", headers=owner).json()["status"] == "completed"


def test_exec267_revoked_device_must_pair_again(tmp_path, monkeypatch):
    _, app, client, _ = _make(tmp_path, monkeypatch)
    paired = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()
    headers = {"Authorization": f"Bearer {paired['token']}"}
    revoked = client.delete(f"/devices/{paired['device_id']}", headers=headers)
    assert revoked.status_code == 200
    denied = client.get("/notes", headers=headers)
    assert denied.status_code == 401
    assert denied.json()["detail"] == "pairing_required"
    assert app.state.sessions.get(headers["Authorization"]) is None


def test_exec268_expired_session_cannot_read_protected_state(tmp_path, monkeypatch):
    _, app, client, _ = _make(tmp_path, monkeypatch)
    headers = _pair(client, OWNER_KEY)
    app.state.sessions[headers["Authorization"]]["expires"] = 0
    denied = client.get("/owner/agent-state", headers=headers)
    assert denied.status_code == 401
    assert denied.json()["detail"] == "pairing_required"


def test_exec269_untrusted_origin_mutation_is_rejected(tmp_path, monkeypatch):
    _, _, client, _ = _make(tmp_path, monkeypatch)
    headers = _pair(client, OWNER_KEY)
    _grant_notes(client, headers)
    denied = client.post(
        "/notes",
        headers={**headers, "Origin": "https://evil.example"},
        json={"title": "Cross site", "content": "blocked"},
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "origin_denied"
    assert client.get("/notes", headers=headers).json() == []


def test_exec270_logout_hides_prior_notes_from_the_next_account(tmp_path, monkeypatch):
    _, _, client, _ = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    _grant_notes(client, owner)
    created = client.post("/notes", headers=owner, json={"title": "Private", "content": "owner-only-cache"})
    assert created.status_code == 200, created.text
    signed_out = client.delete("/pairing", headers=owner)
    assert signed_out.status_code == 200
    assert client.get("/notes", headers=owner).status_code == 401
    nxt = _pair(client, USER_B_KEY)
    listed = client.get("/notes", headers=nxt)
    assert listed.status_code == 200
    assert listed.json() == []
    assert "owner-only-cache" not in listed.text


def test_exec271_renamed_executable_pdf_is_rejected(tmp_path, monkeypatch):
    _, _, client, _ = _make(tmp_path, monkeypatch)
    headers = _pair(client, OWNER_KEY)
    rejected = client.post(
        "/attachments",
        headers=headers,
        json={
            "filename": "report.pdf",
            "content_type": "application/pdf",
            "content_base64": base64.b64encode(b"MZ" + b"\x00" * 64).decode("ascii"),
            "task_id": "task_pdf",
            "consent": True,
        },
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] == "content_type_mismatch"
    assert client.get("/attachments", headers=headers, params={"task_id": "task_pdf"}).json()["attachments"] == []


def test_exec272_zip_bomb_is_rejected_within_bound(tmp_path, monkeypatch):
    _, _, client, _ = _make(tmp_path, monkeypatch)
    headers = _pair(client, OWNER_KEY)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("bomb.txt", b"A" * 3_000_000)
    rejected = client.post(
        "/attachments",
        headers=headers,
        json={
            "filename": "bomb.zip",
            "content_type": "application/zip",
            "content_base64": base64.b64encode(buf.getvalue()).decode("ascii"),
            "task_id": "task_zip",
            "consent": True,
        },
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] in {
        "decompression_ratio_limit_exceeded",
        "decompression_size_limit_exceeded",
    }
    assert client.get("/attachments", headers=headers, params={"task_id": "task_zip"}).json()["attachments"] == []
