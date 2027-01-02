"""WAL-mode SQLite durable state store with integrity check, schedules, coalesced notifications & backup."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from cryptography.fernet import Fernet, InvalidToken


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _schedule_instant(value: str, timezone: str) -> str:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is not None:
        return parsed.astimezone(UTC).isoformat()
    from vayu_engine.tools.reminder_time import ReminderTimeError, reminder_utc

    try:
        return reminder_utc(value, timezone)
    except ReminderTimeError as exc:
        raise ValueError(exc.code) from exc


def _in_quiet_hours(local_dt: datetime, quiet_start: str | None, quiet_end: str | None) -> bool:
    if not quiet_start or not quiet_end:
        return False
    start_h, start_m = (int(part) for part in quiet_start.split(":", 1))
    end_h, end_m = (int(part) for part in quiet_end.split(":", 1))
    current = local_dt.hour * 60 + local_dt.minute
    start = start_h * 60 + start_m
    end = end_h * 60 + end_m
    if start == end:
        return False
    if start < end:
        return start <= current < end
    return current >= start or current < end


class SQLiteIntegrityError(RuntimeError):
    """Raised when SQLite integrity or checkpoint hash verification fails."""


class SQLiteDurableStore:
    """Durable WAL SQLite store for migrations, idempotency, approvals, schedules, and notifications."""

    SCHEMA_VERSION = 2
    BACKUP_SCHEMA_VERSION = 3
    SUPPORTED_BACKUP_SCHEMAS = frozenset({1, 2, 3})

    def __init__(self, db_path: Path, fernet: Fernet, *, migrate: bool = True) -> None:
        self.db_path = db_path
        self._fernet = fernet
        self.recovered_from_damage = False
        self.cancel_migration = False
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        if not migrate:
            return
        try:
            self._init_schema()
        except SQLiteIntegrityError:
            raise
        except sqlite3.DatabaseError:
            # An interrupted migration can leave a readable database. Keep that
            # schema instead of quarantining a file that still passes integrity.
            if self._database_integrity_ok():
                raise
            self._quarantine_damaged()
            self.recovered_from_damage = True
            self._init_schema()

    def _quarantine_damaged(self) -> None:
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        for path in (
            self.db_path,
            Path(str(self.db_path) + "-wal"),
            Path(str(self.db_path) + "-shm"),
        ):
            if path.exists():
                path.replace(path.with_name(f"{path.name}.damaged-{stamp}"))

    def _require_writable(self) -> None:
        # WAL sidecar files can report as non-writable on Windows while SQLite
        # still holds them open. The database file and its directory decide writability.
        candidates = (self.db_path, self.db_path.parent)
        for path in candidates:
            if path.exists() and not os.access(path, os.W_OK):
                raise sqlite3.OperationalError("attempt to write a readonly database")

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
        except sqlite3.Error:
            conn.close()
            raise
        return conn

    def _database_integrity_ok(self) -> bool:
        if not self.db_path.exists():
            return False
        conn = None
        try:
            conn = sqlite3.connect(str(self.db_path), timeout=5.0)
            row = conn.execute("PRAGMA integrity_check;").fetchone()
            return bool(row and str(row[0]).lower() == "ok")
        except sqlite3.DatabaseError:
            return False
        finally:
            if conn is not None:
                conn.close()

    def _init_schema(self) -> None:
        if self.cancel_migration and self.db_path.exists():
            probe = sqlite3.connect(str(self.db_path), timeout=5.0)
            try:
                tables = {
                    row[0]
                    for row in probe.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
                }
                applied = []
                if "schema_migrations" in tables:
                    applied = [
                        int(row[0])
                        for row in probe.execute("SELECT version FROM schema_migrations")
                    ]
            finally:
                probe.close()
            if self.SCHEMA_VERSION not in applied:
                raise SQLiteIntegrityError("migration_cancelled")
        conn = self._connect()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS idempotency_keys (
                    key_id TEXT PRIMARY KEY,
                    account_id TEXT NOT NULL,
                    task_id TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS consumed_approvals (
                    approval_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    consumed_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS schedules (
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
                CREATE TABLE IF NOT EXISTS notifications (
                    notification_id TEXT PRIMARY KEY,
                    account_id TEXT NOT NULL,
                    dedup_key TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    count INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL
                );
                """
            )
            conn.execute(
                "INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (1, _now_iso()),
            )
            columns = {row[1] for row in conn.execute("PRAGMA table_info(schedules)")}
            for name, decl in (
                ("private", "INTEGER NOT NULL DEFAULT 0"),
                ("external_action", "INTEGER NOT NULL DEFAULT 0"),
                ("authorized_external", "INTEGER NOT NULL DEFAULT 0"),
                ("condition_met", "INTEGER NOT NULL DEFAULT 0"),
            ):
                if name not in columns:
                    conn.execute(f"ALTER TABLE schedules ADD COLUMN {name} {decl}")
            conn.execute(
                """CREATE TABLE IF NOT EXISTS schedule_preferences (
                    account_id TEXT PRIMARY KEY,
                    quiet_start TEXT,
                    quiet_end TEXT,
                    timezone TEXT NOT NULL DEFAULT 'UTC'
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS schedule_caps (
                    account_id TEXT PRIMARY KEY,
                    provider_call_cap INTEGER,
                    provider_calls_used INTEGER NOT NULL DEFAULT 0
                )"""
            )
            conn.execute(
                "INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (self.SCHEMA_VERSION, _now_iso()),
            )
            conn.commit()
        except SQLiteIntegrityError:
            conn.rollback()
            raise
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def migration_status(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT version, applied_at FROM schema_migrations ORDER BY version"
            ).fetchall()
        return {
            "schema_version": self.SCHEMA_VERSION,
            "applied_versions": [int(row["version"]) for row in rows],
            "recovery_strategy": "quarantine_damaged_database_and_recreate",
        }

    def verify_integrity(self) -> bool:
        try:
            with self._connect() as conn:
                row = conn.execute("PRAGMA integrity_check;").fetchone()
                return bool(row and str(row[0]).lower() == "ok")
        except sqlite3.DatabaseError:
            return False

    def record_effect(self, *, key_id: str, account_id: str, task_id: str) -> bool:
        """Record one completed effect. A repeated key leaves the first row unchanged."""
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO idempotency_keys (key_id, account_id, task_id, created_at) VALUES (?, ?, ?, ?)",
                (key_id, account_id, task_id, _now_iso()),
            )
            conn.commit()
            return cursor.rowcount == 1

    def list_effects(self, *, account_id: str, task_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT key_id, account_id, task_id, created_at FROM idempotency_keys WHERE account_id = ? AND task_id = ? ORDER BY created_at",
                (account_id, task_id),
            ).fetchall()
        return [dict(row) for row in rows]

    def consume_approval_atomic(self, *, approval_id: str, task_id: str, payload_digest: str) -> None:
        """Atomically record approval consumption; rejects duplicate/replay via UNIQUE constraint."""
        with self._connect() as conn:
            try:
                conn.execute(
                    "INSERT INTO consumed_approvals (approval_id, task_id, payload_digest, consumed_at) VALUES (?, ?, ?, ?)",
                    (approval_id, task_id, payload_digest, _now_iso()),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                raise ValueError("approval_already_consumed") from exc

    # --- Schedules ---
    def create_schedule(
        self,
        *,
        account_id: str,
        title: str,
        timezone: str,
        interval_minutes: int,
        start_at_utc: str,
        end_at_utc: str | None = None,
        private: bool = False,
        external_action: bool = False,
        authorized_external: bool = False,
    ) -> dict[str, Any]:
        self._require_writable()
        try:
            ZoneInfo(timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("invalid_datetime_or_timezone") from exc
        if external_action and not authorized_external:
            raise PermissionError("external_authorization_required")
        start_utc = _schedule_instant(start_at_utc, timezone)
        end_utc = _schedule_instant(end_at_utc, timezone) if end_at_utc else None
        sid = f"sch_{uuid.uuid4().hex[:10]}"
        now = _now_iso()
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO schedules
                (schedule_id, account_id, title, timezone, interval_minutes, next_run_utc, end_at_utc, status, run_count, last_run_slot, created_at, private, external_action, authorized_external, condition_met)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'active', 0, NULL, ?, ?, ?, ?, 0)""",
                (
                    sid,
                    account_id,
                    title.strip()[:120],
                    timezone,
                    max(1, interval_minutes),
                    start_utc,
                    end_utc,
                    now,
                    int(private),
                    int(external_action),
                    int(authorized_external),
                ),
            )
            conn.commit()
        return self.get_schedule(sid, account_id=account_id)

    def get_schedule(self, schedule_id: str, *, account_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM schedules WHERE schedule_id = ?", (schedule_id,)).fetchone()
        if not row or row["account_id"] != account_id:
            raise KeyError("schedule_not_found")
        return dict(row)

    def list_schedules(self, *, account_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM schedules WHERE account_id = ? ORDER BY created_at DESC", (account_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    def update_schedule_status(self, schedule_id: str, *, account_id: str, status: str) -> dict[str, Any]:
        if status not in {"active", "paused", "cancelled", "expired"}:
            raise ValueError("invalid_schedule_status")
        self.get_schedule(schedule_id, account_id=account_id)
        with self._connect() as conn:
            conn.execute("UPDATE schedules SET status = ? WHERE schedule_id = ?", (status, schedule_id))
            conn.commit()
        return self.get_schedule(schedule_id, account_id=account_id)

    def update_schedule(
        self,
        schedule_id: str,
        *,
        account_id: str,
        title: str | None = None,
        interval_minutes: int | None = None,
        next_run_utc: str | None = None,
        end_at_utc: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        current = self.get_schedule(schedule_id, account_id=account_id)
        if status is not None and status not in {"active", "paused", "cancelled", "expired"}:
            raise ValueError("invalid_schedule_status")
        fields: list[str] = []
        values: list[Any] = []
        if title is not None:
            cleaned = title.strip()[:120]
            if not cleaned:
                raise ValueError("invalid_schedule_title")
            fields.append("title = ?")
            values.append(cleaned)
        if interval_minutes is not None:
            if interval_minutes < 1:
                raise ValueError("invalid_schedule_interval")
            fields.append("interval_minutes = ?")
            values.append(int(interval_minutes))
        if next_run_utc is not None:
            fields.append("next_run_utc = ?")
            values.append(_schedule_instant(next_run_utc, str(current["timezone"])))
        if end_at_utc is not None:
            fields.append("end_at_utc = ?")
            values.append(_schedule_instant(end_at_utc, str(current["timezone"])))
        if status is not None:
            fields.append("status = ?")
            values.append(status)
        if not fields:
            raise ValueError("schedule_update_required")
        values.append(schedule_id)
        with self._connect() as conn:
            conn.execute(f"UPDATE schedules SET {', '.join(fields)} WHERE schedule_id = ?", values)
            conn.commit()
        return self.get_schedule(schedule_id, account_id=account_id)

    def set_schedule_cap(self, *, account_id: str, provider_call_cap: int | None) -> dict[str, Any]:
        if provider_call_cap is not None and provider_call_cap < 0:
            raise ValueError("invalid_provider_call_cap")
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT provider_calls_used FROM schedule_caps WHERE account_id = ?", (account_id,)
            ).fetchone()
            used = int(existing["provider_calls_used"]) if existing else 0
            conn.execute(
                """INSERT INTO schedule_caps (account_id, provider_call_cap, provider_calls_used)
                VALUES (?, ?, ?)
                ON CONFLICT(account_id) DO UPDATE SET provider_call_cap = excluded.provider_call_cap""",
                (account_id, provider_call_cap, used),
            )
            conn.commit()
        return self.get_schedule_cap(account_id=account_id)

    def get_schedule_cap(self, *, account_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM schedule_caps WHERE account_id = ?", (account_id,)
            ).fetchone()
        if not row:
            return {"account_id": account_id, "provider_call_cap": None, "provider_calls_used": 0}
        return dict(row)

    def delete_schedule(self, schedule_id: str, *, account_id: str) -> bool:
        self.get_schedule(schedule_id, account_id=account_id)
        with self._connect() as conn:
            conn.execute("DELETE FROM schedules WHERE schedule_id = ?", (schedule_id,))
            conn.commit()
        return True

    def set_schedule_preferences(
        self,
        *,
        account_id: str,
        quiet_start: str | None,
        quiet_end: str | None,
        timezone: str,
    ) -> dict[str, Any]:
        try:
            ZoneInfo(timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("invalid_datetime_or_timezone") from exc
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO schedule_preferences (account_id, quiet_start, quiet_end, timezone)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(account_id) DO UPDATE SET
                    quiet_start = excluded.quiet_start,
                    quiet_end = excluded.quiet_end,
                    timezone = excluded.timezone""",
                (account_id, quiet_start, quiet_end, timezone),
            )
            conn.commit()
        return self.get_schedule_preferences(account_id=account_id)

    def get_schedule_preferences(self, *, account_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM schedule_preferences WHERE account_id = ?", (account_id,)
            ).fetchone()
        if not row:
            return {"account_id": account_id, "quiet_start": None, "quiet_end": None, "timezone": "UTC"}
        return dict(row)

    def mark_schedule_condition(self, schedule_id: str, *, account_id: str) -> dict[str, Any]:
        self.get_schedule(schedule_id, account_id=account_id)
        with self._connect() as conn:
            conn.execute(
                "UPDATE schedules SET condition_met = 1, status = 'expired' WHERE schedule_id = ?",
                (schedule_id,),
            )
            conn.commit()
        return self.get_schedule(schedule_id, account_id=account_id)

    def tick_schedules(self, *, now_utc: str, account_id: str | None = None) -> list[dict[str, Any]]:
        """Fire each due schedule once. Missed slots collapse to one catch-up."""
        now_dt = datetime.fromisoformat(now_utc)
        if now_dt.tzinfo is None:
            now_dt = now_dt.replace(tzinfo=UTC)
        fired: list[dict[str, Any]] = []
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if account_id:
                rows = conn.execute(
                    "SELECT * FROM schedules WHERE status = 'active' AND account_id = ?", (account_id,)
                ).fetchall()
                prefs = {
                    account_id: conn.execute(
                        "SELECT * FROM schedule_preferences WHERE account_id = ?", (account_id,)
                    ).fetchone()
                }
                cap_rows = conn.execute(
                    "SELECT * FROM schedule_caps WHERE account_id = ?", (account_id,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM schedules WHERE status = 'active'").fetchall()
                prefs = {
                    row["account_id"]: row
                    for row in conn.execute("SELECT * FROM schedule_preferences").fetchall()
                }
                cap_rows = conn.execute("SELECT * FROM schedule_caps").fetchall()
            caps = {row["account_id"]: dict(row) for row in cap_rows}
            for row in rows:
                if row["condition_met"]:
                    conn.execute(
                        "UPDATE schedules SET status = 'expired' WHERE schedule_id = ?",
                        (row["schedule_id"],),
                    )
                    continue
                next_dt = datetime.fromisoformat(row["next_run_utc"])
                if next_dt.tzinfo is None:
                    next_dt = next_dt.replace(tzinfo=UTC)
                end_dt = datetime.fromisoformat(row["end_at_utc"]) if row["end_at_utc"] else None
                if end_dt and end_dt.tzinfo is None:
                    end_dt = end_dt.replace(tzinfo=UTC)
                if end_dt and now_dt > end_dt:
                    conn.execute("UPDATE schedules SET status = 'expired' WHERE schedule_id = ?", (row["schedule_id"],))
                    continue
                if now_dt < next_dt:
                    continue
                interval = timedelta(minutes=int(row["interval_minutes"]))
                slot_dt = next_dt
                missed = 0
                while slot_dt + interval <= now_dt:
                    slot_dt = slot_dt + interval
                    missed += 1
                slot = slot_dt.isoformat()
                if row["last_run_slot"] == slot:
                    continue
                nxt_dt = slot_dt + interval
                while nxt_dt <= now_dt:
                    nxt_dt = nxt_dt + interval
                nxt = nxt_dt.isoformat()
                new_status = "expired" if (end_dt and nxt_dt > end_dt) else "active"
                claimed = conn.execute(
                    """UPDATE schedules
                    SET run_count = run_count + 1, last_run_slot = ?, next_run_utc = ?, status = ?
                    WHERE schedule_id = ? AND COALESCE(last_run_slot, '') != ?""",
                    (slot, nxt, new_status, row["schedule_id"], slot),
                )
                if claimed.rowcount != 1:
                    continue
                zone = ZoneInfo(row["timezone"])
                pref = prefs.get(row["account_id"])
                quiet_zone = ZoneInfo(pref["timezone"]) if pref and pref["timezone"] else zone
                quiet = bool(
                    pref
                    and _in_quiet_hours(
                        now_dt.astimezone(quiet_zone), pref["quiet_start"], pref["quiet_end"]
                    )
                )
                private = bool(row["private"])
                delivery = "suppressed_quiet_hours" if quiet else "due"
                message = "Private reminder" if private or quiet else row["title"]
                provider_call = "not_requested"
                if row["external_action"]:
                    cap = caps.get(row["account_id"])
                    limit = None if not cap else cap.get("provider_call_cap")
                    used = 0 if not cap else int(cap.get("provider_calls_used") or 0)
                    if limit is not None and used >= int(limit):
                        provider_call = "capped"
                    else:
                        provider_call = "counted" if limit is not None else "uncapped"
                        if limit is not None:
                            used += 1
                            conn.execute(
                                """INSERT INTO schedule_caps (account_id, provider_call_cap, provider_calls_used)
                                VALUES (?, ?, ?)
                                ON CONFLICT(account_id) DO UPDATE SET provider_calls_used = excluded.provider_calls_used""",
                                (row["account_id"], int(limit), used),
                            )
                            caps[row["account_id"]] = {
                                "account_id": row["account_id"],
                                "provider_call_cap": int(limit),
                                "provider_calls_used": used,
                            }
                fired.append(
                    {
                        "schedule_id": row["schedule_id"],
                        "execution_id": f"{row['schedule_id']}:{slot}",
                        "slot": slot,
                        "next_run_utc": nxt,
                        "next_run_local": nxt_dt.astimezone(zone).isoformat(),
                        "status": new_status,
                        "missed_slots": missed,
                        "recovery_policy": "one_catch_up",
                        "delivery": delivery,
                        "check_result": "missed" if missed else "on_time",
                        "task_completed": False,
                        "notification_message": message,
                        "external_action": bool(row["external_action"]),
                        "external_send": False,
                        "provider_call": provider_call,
                    }
                )
            conn.commit()
        return fired

    # --- Notifications (coalesced) ---
    def emit_notification(
        self, *, account_id: str, dedup_key: str, severity: str, message: str
    ) -> dict[str, Any]:
        """Coalesce repeated identical failures instead of spamming alerts."""
        now = _now_iso()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT * FROM notifications WHERE account_id = ? AND dedup_key = ?", (account_id, dedup_key)
            ).fetchone()
            if existing:
                conn.execute(
                    "UPDATE notifications SET count = count + 1, updated_at = ?, message = ? WHERE notification_id = ?",
                    (now, message[:240], existing["notification_id"]),
                )
                conn.commit()
                row = conn.execute(
                    "SELECT * FROM notifications WHERE notification_id = ?", (existing["notification_id"],)
                ).fetchone()
                return {**dict(row), "coalesced": True}
            nid = f"ntf_{uuid.uuid4().hex[:10]}"
            conn.execute(
                "INSERT INTO notifications (notification_id, account_id, dedup_key, severity, message, count, updated_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
                (nid, account_id, dedup_key[:80], severity[:20], message[:240], now),
            )
            conn.commit()
            return {
                "notification_id": nid,
                "account_id": account_id,
                "dedup_key": dedup_key,
                "severity": severity,
                "message": message[:240],
                "count": 1,
                "updated_at": now,
                "coalesced": False,
            }

    def list_notifications(self, *, account_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM notifications WHERE account_id = ? ORDER BY updated_at DESC LIMIT 50",
                (account_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    # --- Encrypted Backup & Isolated Restore ---
    def export_encrypted_backup(
        self,
        *,
        notes: list[dict[str, Any]] | None = None,
        conversations: list[dict[str, Any]] | None = None,
        tasks: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        if not self.verify_integrity():
            raise SQLiteIntegrityError("sqlite_integrity_check_failed")
        with self._connect() as conn:
            data = {
                "schema_version": self.BACKUP_SCHEMA_VERSION,
                "exported_at": _now_iso(),
                "schedules": [dict(r) for r in conn.execute("SELECT * FROM schedules").fetchall()],
                "notifications": [dict(r) for r in conn.execute("SELECT * FROM notifications").fetchall()],
                "notes": list(notes or []),
                "conversations": list(conversations or []),
                "tasks": list(tasks or []),
                "contains_secrets": False,
            }
        raw = json.dumps(data, sort_keys=True).encode()
        token = self._fernet.encrypt(raw).decode("ascii")
        return {
            "backup_blob": token,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "contains_secrets": False,
            "contents": ["schedules", "notifications", "notes", "conversations", "tasks"],
            "retention": "kept until the owner deletes the backup blob",
            "schema_version": self.BACKUP_SCHEMA_VERSION,
        }

    def restore_encrypted_backup(self, backup_blob: str, expected_sha256: str | None = None) -> dict[str, Any]:
        try:
            raw = self._fernet.decrypt(backup_blob.encode("ascii"))
        except (InvalidToken, ValueError) as exc:
            raise SQLiteIntegrityError("invalid_backup_token") from exc
        actual_sha = hashlib.sha256(raw).hexdigest()
        if expected_sha256 and actual_sha != expected_sha256:
            raise SQLiteIntegrityError("backup_sha256_mismatch")
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict) or data.get("schema_version") not in self.SUPPORTED_BACKUP_SCHEMAS:
            raise SQLiteIntegrityError("unsupported_backup_schema")
        schedules = data.get("schedules", [])
        if not isinstance(schedules, list):
            raise SQLiteIntegrityError("invalid_backup_schema")
        required = {
            "schedule_id",
            "account_id",
            "title",
            "timezone",
            "interval_minutes",
            "next_run_utc",
            "status",
            "run_count",
            "created_at",
        }
        for item in schedules:
            if not isinstance(item, dict) or not required.issubset(item):
                raise SQLiteIntegrityError("invalid_backup_schema")
        notes = data.get("notes", [])
        conversations = data.get("conversations", [])
        tasks = data.get("tasks", [])
        notifications = data.get("notifications", [])
        if data.get("schema_version") == self.BACKUP_SCHEMA_VERSION and not all(
            isinstance(section, list) for section in (notes, conversations, tasks, notifications)
        ):
            raise SQLiteIntegrityError("invalid_backup_schema")
        restored_s = 0
        restored_n = 0
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            for s in schedules:
                conn.execute(
                    """INSERT OR IGNORE INTO schedules
                    (schedule_id, account_id, title, timezone, interval_minutes, next_run_utc, end_at_utc, status, run_count, last_run_slot, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        s["schedule_id"], s["account_id"], s["title"], s["timezone"],
                        s["interval_minutes"], s["next_run_utc"], s.get("end_at_utc"),
                        s["status"], s["run_count"], s.get("last_run_slot"), s["created_at"],
                    ),
                )
                restored_s += 1
            if isinstance(notifications, list):
                for item in notifications:
                    if not isinstance(item, dict) or not item.get("notification_id"):
                        raise SQLiteIntegrityError("invalid_backup_schema")
                    conn.execute(
                        """INSERT OR IGNORE INTO notifications
                        (notification_id, account_id, dedup_key, severity, message, count, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (
                            item["notification_id"],
                            item["account_id"],
                            item["dedup_key"],
                            item["severity"],
                            item["message"],
                            item.get("count", 1),
                            item["updated_at"],
                        ),
                    )
                    restored_n += 1
            conn.commit()
        except SQLiteIntegrityError:
            conn.rollback()
            raise
        except Exception as exc:
            conn.rollback()
            raise SQLiteIntegrityError("restore_interrupted") from exc
        finally:
            conn.close()
        return {
            "restored_schedules": restored_s,
            "restored_notifications": restored_n,
            "notes": notes if isinstance(notes, list) else [],
            "conversations": conversations if isinstance(conversations, list) else [],
            "tasks": tasks if isinstance(tasks, list) else [],
            "sha256": actual_sha,
            "schema_version": data.get("schema_version"),
        }
