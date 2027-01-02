"""Backup schema checks, migration status and disposable restore."""

from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_KEY = "U" * 36


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_backup_restore_keeps_schema_keys_and_account_bounds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(data_dir=tmp_path / "primary", encryption_key=key)
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    _pair(owner, OWNER_KEY)
    _pair(user, USER_KEY)

    migrations = owner.get("/diagnostics").json()["sqlite_migrations"]
    assert migrations["schema_version"] == 2
    assert migrations["applied_versions"] == [1, 2]
    assert migrations["recovery_strategy"] == "quarantine_damaged_database_and_recreate"

    owner.post(
        "/schedules",
        json={"title": "Owner slot", "timezone": "UTC", "interval_minutes": 30, "start_at_utc": "2026-12-30T10:00:00+00:00"},
    )
    user_slot = user.post(
        "/schedules",
        json={"title": "User slot", "timezone": "UTC", "interval_minutes": 30, "start_at_utc": "2026-12-30T11:00:00+00:00"},
    ).json()
    backup = owner.post("/state/backup").json()
    assert backup["contents"] == ["schedules", "notifications", "notes", "conversations", "tasks"]
    assert backup["retention"]
    assert backup["contains_secrets"] is False
    assert OWNER_KEY not in json.dumps(backup)

    exported = owner.get("/memory/export").json()
    assert OWNER_KEY not in json.dumps(exported)
    assert exported["schema_version"] == 1

    disposable = VayuConfig(data_dir=tmp_path / "disposable", encryption_key=key)
    restored_app = create_app(disposable)
    restored_owner = TestClient(restored_app)
    _pair(restored_owner, OWNER_KEY)
    ok = restored_owner.post(
        "/state/restore",
        json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]},
    )
    assert ok.status_code == 200
    assert ok.json()["restored_schedules"] == 2
    titles = [row["title"] for row in restored_owner.get("/schedules").json()]
    assert titles == ["Owner slot"]
    restored_user = TestClient(restored_app)
    _pair(restored_user, USER_KEY)
    user_titles = [row["title"] for row in restored_user.get("/schedules").json()]
    assert user_titles == ["User slot"]
    assert user_slot["account_id"] == "user_b"

    wrong = Fernet.generate_key()
    foreign = Fernet(wrong).encrypt(b'{"schema_version":2,"schedules":[],"contains_secrets":false}').decode("ascii")
    denied = owner.post("/state/restore", json={"backup_blob": foreign, "sha256": "ab" * 32})
    assert denied.status_code == 422

    raw = json.dumps({"schema_version": 99, "schedules": [], "contains_secrets": False}, sort_keys=True).encode()
    bad_schema = Fernet(key.encode("ascii")).encrypt(raw).decode("ascii")
    rejected = owner.post(
        "/state/restore",
        json={"backup_blob": bad_schema, "sha256": hashlib.sha256(raw).hexdigest()},
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] == "unsupported_backup_schema"

    app.state.vayu.sqlite.consume_approval_atomic(approval_id="apr_b", task_id="tsk_b", payload_digest="d")
    with pytest.raises(ValueError, match="approval_already_consumed"):
        app.state.vayu.sqlite.consume_approval_atomic(approval_id="apr_b", task_id="tsk_b", payload_digest="d")

    db_path = app.state.vayu.sqlite.db_path
    locked = [db_path, Path(str(db_path) + "-wal"), Path(str(db_path) + "-shm")]
    for path in locked:
        if path.exists():
            os.chmod(path, stat.S_IREAD)
    try:
        blocked = owner.post(
            "/schedules",
            json={
                "title": "Readonly",
                "timezone": "UTC",
                "interval_minutes": 15,
                "start_at_utc": "2026-12-30T12:00:00+00:00",
            },
        )
    finally:
        for path in locked:
            if path.exists():
                os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    assert blocked.status_code == 503
    assert blocked.json()["detail"] == "storage_unavailable"
