"""Redacted incident records for credential revocation and a cancelled migration."""

from __future__ import annotations

import gc
import json
import sqlite3
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "9" * 36
USER_B_KEY = "a" * 36
SECRET = "sk-incident-ce134-secret"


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


def _make(tmp_path: Path, monkeypatch, *, migrate: bool = True):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        migrate_on_start=migrate,
    )
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce134_revoked_credential_writes_a_redacted_incident(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    assert client.post("/owner/reauth", headers=owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    created = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "gemini", "label": "incident", "secret_value": SECRET},
    )
    assert created.status_code == 200, created.text
    credential_id = created.json()["credential_id"]
    revoked = client.patch(
        f"/owner/credentials/{credential_id}/status",
        headers=owner,
        json={"status": "revoked", "expected_version": created.json()["version"]},
    )
    assert revoked.status_code == 200, revoked.text
    listed = client.get("/owner/incidents", headers=owner)
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"]
    assert len(items) == 1
    incident = items[0]
    assert incident["kind"] == "credential_revoked"
    assert incident["detail"]["credential_id"] == credential_id
    assert [step["event"] for step in incident["timeline"]] == ["detected", "contained"]
    assert "revoked" in incident["containment"]
    assert "new owner-approved secret" in incident["rollback"]
    blob = json.dumps(listed.json())
    assert SECRET not in blob
    assert OWNER_KEY not in blob
    denied = client.get("/owner/incidents", headers=_pair(client, USER_B_KEY))
    assert denied.status_code == 403
    restarted = TestClient(create_app(cfg))
    again = restarted.get("/owner/incidents", headers=_pair(restarted))
    assert again.status_code == 200, again.text
    assert again.json()["items"][0]["incident_id"] == incident["incident_id"]
    assert SECRET not in again.text


def test_ce134_cancelled_migration_records_containment_and_keeps_schema_one(tmp_path, monkeypatch):
    cfg, app, client, = _make(tmp_path, monkeypatch, migrate=False)
    _schema_one(cfg.data_dir / "vayu_state.db")
    del client
    del app
    gc.collect()
    client = TestClient(create_app(cfg))
    owner = _pair(client)
    cancelled = client.post("/state/migration/apply", headers=owner, json={"cancel": True})
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["applied_versions"] == [1]
    incidents = client.get("/owner/incidents", headers=owner).json()["items"]
    assert len(incidents) == 1
    incident = incidents[0]
    assert incident["kind"] == "migration_cancelled"
    assert incident["detail"]["applied_versions"] == [1]
    assert incident["detail"]["unchanged"] is True
    assert "previous schema" in incident["containment"]
    assert "without cancel" in incident["rollback"]
    conn = sqlite3.connect(cfg.data_dir / "vayu_state.db")
    versions = [row[0] for row in conn.execute("SELECT version FROM schema_migrations")]
    title = conn.execute("SELECT title FROM schedules WHERE schedule_id = 'sch_old'").fetchone()[0]
    conn.close()
    assert versions == [1]
    assert title == "Legacy slot"
    conn = sqlite3.connect(cfg.data_dir / "vayu_state.db")
    conn.close()
