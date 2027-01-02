"""Upgrade a schema 1 database and restore the pre-upgrade copy."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

from cryptography.fernet import Fernet

from vayu_engine.models.sqlite_store import SQLiteDurableStore


def _schema_one(path: Path) -> None:
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        );
        CREATE TABLE schedules (
            schedule_id TEXT PRIMARY KEY,
            account_id TEXT NOT NULL,
            title TEXT NOT NULL,
            timezone TEXT NOT NULL,
            interval_minutes INTEGER NOT NULL,
            next_run_utc TEXT NOT NULL,
            end_at_utc TEXT,
            status TEXT NOT NULL,
            run_count INTEGER NOT NULL DEFAULT 0,
            last_run_slot TEXT,
            created_at TEXT NOT NULL
        );
        INSERT INTO schema_migrations (version, applied_at) VALUES (1, '2026-01-01T00:00:00+00:00');
        INSERT INTO schedules (
            schedule_id, account_id, title, timezone, interval_minutes,
            next_run_utc, status, run_count, created_at
        ) VALUES (
            'sch_old', 'owner', 'Legacy slot', 'UTC', 30,
            '2026-12-30T10:00:00+00:00', 'active', 0, '2026-01-01T00:00:00+00:00'
        );
        """
    )
    conn.commit()
    conn.close()


def test_schema_one_upgrades_and_preupgrade_copy_rolls_back(tmp_path: Path):
    db_path = tmp_path / "vayu_state.db"
    _schema_one(db_path)
    backup = tmp_path / "vayu_state.schema1.db"
    shutil.copy2(db_path, backup)

    store = SQLiteDurableStore(db_path, Fernet(Fernet.generate_key()))
    status = store.migration_status()
    assert status["schema_version"] == 2
    assert status["applied_versions"] == [1, 2]
    kept = store.get_schedule("sch_old", account_id="owner")
    assert kept["title"] == "Legacy slot"
    assert kept["private"] == 0
    assert kept["external_action"] == 0

    restored = tmp_path / "restored.db"
    shutil.copy2(backup, restored)
    conn = sqlite3.connect(restored)
    versions = [row[0] for row in conn.execute("SELECT version FROM schema_migrations")]
    columns = {row[1] for row in conn.execute("PRAGMA table_info(schedules)")}
    title = conn.execute("SELECT title FROM schedules WHERE schedule_id = 'sch_old'").fetchone()[0]
    conn.close()
    assert versions == [1]
    assert "private" not in columns
    assert title == "Legacy slot"

    rolled = SQLiteDurableStore(restored, Fernet(Fernet.generate_key()))
    assert rolled.migration_status()["applied_versions"] == [1, 2]
    assert rolled.get_schedule("sch_old", account_id="owner")["title"] == "Legacy slot"
