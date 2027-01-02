"""Backup, preview, fault, boundary, and migration checks for WQ-481 through WQ-487."""

from __future__ import annotations

import gc
import sqlite3
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "e" * 36
USER_B_KEY = "f" * 36


def _make(tmp_path: Path, monkeypatch, *, migrate: bool = True):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=key,
        migrate_on_start=migrate,
    )
    app = create_app(cfg)
    return cfg, app, TestClient(app), key


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _seed(client: TestClient, owner: dict[str, str]) -> tuple[dict, dict]:
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    note = client.post(
        "/notes",
        headers=owner,
        json={"title": "Backup note", "content": "wq-backup-body"},
    ).json()
    task = client.post(
        "/commands",
        headers=owner,
        json={"text": "calculate 3 + 3", "mode": "agent"},
    ).json()
    return note, task


def _schema_one(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
        CREATE TABLE schedules (
            schedule_id TEXT PRIMARY KEY, account_id TEXT NOT NULL, title TEXT NOT NULL,
            timezone TEXT NOT NULL, interval_minutes INTEGER NOT NULL, next_run_utc TEXT NOT NULL,
            end_at_utc TEXT, status TEXT NOT NULL, run_count INTEGER NOT NULL DEFAULT 0,
            last_run_slot TEXT, created_at TEXT NOT NULL
        );
        INSERT INTO schema_migrations (version, applied_at) VALUES (1, '2026-01-01T00:00:00+00:00');
        INSERT INTO schedules (
            schedule_id, account_id, title, timezone, interval_minutes, next_run_utc, status, run_count, created_at
        ) VALUES ('sch_old', 'owner', 'Legacy slot', 'UTC', 30, '2026-12-30T10:00:00+00:00', 'active', 0, '2026-01-01T00:00:00+00:00');
        """
    )
    conn.commit()
    conn.close()


def test_wq481_backup_migrate_and_isolated_restore_keep_records(tmp_path, monkeypatch):
    cfg, app, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    note, task = _seed(client, owner)
    backup = client.post("/state/backup", headers=owner)
    assert backup.status_code == 200, backup.text
    blob = backup.json()
    assert blob["contains_secrets"] is False
    isolated_cfg = VayuConfig(data_dir=tmp_path / "isolated", encryption_key=key)
    isolated = TestClient(create_app(isolated_cfg))
    restored_owner = _pair(isolated)
    restored = isolated.post(
        "/state/restore",
        headers=restored_owner,
        json={"backup_blob": blob["backup_blob"], "sha256": blob["sha256"]},
    )
    assert restored.status_code == 200, restored.text
    notes = isolated.get("/notes", headers=restored_owner).json()
    assert any(item["note_id"] == note["note_id"] and item["content"] == "wq-backup-body" for item in notes)
    stored = isolated.get(f"/tasks/{task['task_id']}", headers=restored_owner).json()
    assert stored["task_id"] == task["task_id"]
    diag = isolated.get("/diagnostics", headers=restored_owner).json()
    assert diag["sqlite_integrity_ok"] is True
    assert diag["sqlite_migrations"]["applied_versions"] == [1, 2]
    assert cfg.data_dir.exists()
    del app


def test_wq482_backup_preview_does_not_write_or_claim_restore(tmp_path, monkeypatch):
    cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _seed(client, owner)
    before = sorted(path.name for path in cfg.data_dir.rglob("*") if path.is_file())
    preview = client.post("/state/backup/preview", headers=owner)
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["dispatched"] is False
    assert body["mutated"] is False
    assert body["claims_integrity_valid"] is False
    assert body["note_count"] == 1
    assert body["task_count"] >= 1
    after = sorted(path.name for path in cfg.data_dir.rglob("*") if path.is_file())
    assert after == before
    backup = client.post("/state/backup", headers=owner).json()
    restore_preview = client.post(
        "/state/restore/preview",
        headers=owner,
        json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]},
    )
    assert restore_preview.status_code == 200, restore_preview.text
    assert restore_preview.json()["dispatched"] is False
    assert restore_preview.json()["mutated"] is False
    assert restore_preview.json()["claims_integrity_valid"] is False
    assert client.get("/notes", headers=owner).json()[0]["content"] == "wq-backup-body"


def test_wq483_corrupt_backup_fails_closed(tmp_path, monkeypatch):
    _cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _seed(client, owner)
    backup = client.post("/state/backup", headers=owner).json()
    blob = backup["backup_blob"]
    flipped = blob[:20] + ("A" if blob[20] != "A" else "B") + blob[21:]
    rejected = client.post(
        "/state/restore",
        headers=owner,
        json={"backup_blob": flipped, "sha256": backup["sha256"]},
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] == "invalid_backup_token"
    assert client.get("/notes", headers=owner).json()[0]["content"] == "wq-backup-body"


def test_wq484_other_account_cannot_restore_owner_backup(tmp_path, monkeypatch):
    _cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _seed(client, owner)
    backup = client.post("/state/backup", headers=owner).json()
    denied = client.post(
        "/state/restore",
        headers=_pair(client, USER_B_KEY),
        json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]},
    )
    assert denied.status_code == 403
    preview_denied = client.post("/state/backup/preview", headers=_pair(client, USER_B_KEY))
    assert preview_denied.status_code == 403
    assert client.get("/notes", headers=owner).json()[0]["content"] == "wq-backup-body"


def test_wq485_cancelled_migration_leaves_schema_one(tmp_path, monkeypatch):
    cfg, app, client, _key = _make(tmp_path, monkeypatch, migrate=False)
    _schema_one(cfg.data_dir / "vayu_state.db")
    del client
    del app
    gc.collect()
    app = create_app(cfg)
    client = TestClient(app)
    owner = _pair(client)
    cancelled = client.post("/state/migration/apply", headers=owner, json={"cancel": True})
    assert cancelled.status_code == 200, cancelled.text
    body = cancelled.json()
    assert body["cancelled"] is True
    assert body["applied_versions"] == [1]
    assert body["unchanged"] is True
    conn = sqlite3.connect(cfg.data_dir / "vayu_state.db")
    title = conn.execute("SELECT title FROM schedules WHERE schedule_id = 'sch_old'").fetchone()[0]
    versions = [row[0] for row in conn.execute("SELECT version FROM schema_migrations")]
    conn.close()
    assert title == "Legacy slot"
    assert versions == [1]


def test_wq486_resume_after_cancelled_migration_keeps_legacy_row(tmp_path, monkeypatch):
    cfg, app, client, _key = _make(tmp_path, monkeypatch, migrate=False)
    _schema_one(cfg.data_dir / "vayu_state.db")
    del client
    del app
    gc.collect()
    app = create_app(cfg)
    client = TestClient(app)
    owner = _pair(client)
    cancelled = client.post("/state/migration/apply", headers=owner, json={"cancel": True}).json()
    assert cancelled["applied_versions"] == [1]
    resumed = client.post("/state/migration/apply", headers=owner, json={"cancel": False})
    assert resumed.status_code == 200, resumed.text
    body = resumed.json()
    assert body["cancelled"] is False
    assert body["applied_versions"] == [1, 2]
    assert body["integrity_ok"] is True
    again = client.post("/state/migration/apply", headers=owner, json={"cancel": False}).json()
    assert again["applied_versions"] == [1, 2]
    conn = sqlite3.connect(cfg.data_dir / "vayu_state.db")
    title = conn.execute("SELECT title FROM schedules WHERE schedule_id = 'sch_old'").fetchone()[0]
    columns = {row[1] for row in conn.execute("PRAGMA table_info(schedules)")}
    conn.close()
    assert title == "Legacy slot"
    assert "private" in columns


def test_wq487_corrupt_restore_then_valid_restore_keeps_integrity(tmp_path, monkeypatch):
    _cfg, _app, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    note, task = _seed(client, owner)
    backup = client.post("/state/backup", headers=owner).json()
    blob = backup["backup_blob"]
    flipped = blob[:20] + ("A" if blob[20] != "A" else "B") + blob[21:]
    rejected = client.post(
        "/state/restore",
        headers=owner,
        json={"backup_blob": flipped, "sha256": backup["sha256"]},
    )
    assert rejected.status_code == 422
    isolated = TestClient(create_app(VayuConfig(data_dir=tmp_path / "isolated", encryption_key=key)))
    restored_owner = _pair(isolated)
    restored = isolated.post(
        "/state/restore",
        headers=restored_owner,
        json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]},
    )
    assert restored.status_code == 200, restored.text
    notes = isolated.get("/notes", headers=restored_owner).json()
    assert any(item["note_id"] == note["note_id"] for item in notes)
    assert isolated.get(f"/tasks/{task['task_id']}", headers=restored_owner).status_code == 200
    assert isolated.get("/diagnostics", headers=restored_owner).json()["sqlite_integrity_ok"] is True
