"""WAL-mode SQLite durable state store with integrity check, schedules, coalesced notifications & backup."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


class SQLiteIntegrityError(RuntimeError):
    """Raised when SQLite integrity or checkpoint hash verification fails."""


class SQLiteDurableStore:
    """Durable WAL SQLite store for migrations, idempotency, approvals, schedules, and notifications."""

    SCHEMA_VERSION = 1

    def __init__(self, db_path: Path, fernet: Fernet) -> None:
        self.db_path = db_path
        self._fernet = fernet
        self.recovered_from_damage = False
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._init_schema()
        except sqlite3.DatabaseError:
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

    def _init_schema(self) -> None:
        with self._connect() as conn:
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
                (self.SCHEMA_VERSION, _now_iso()),
            )
            conn.commit()

    def verify_integrity(self) -> bool:
        try:
            with self._connect() as conn:
                row = conn.execute("PRAGMA integrity_check;").fetchone()
                return bool(row and str(row[0]).lower() == "ok")
        except sqlite3.DatabaseError:
            return False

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
    ) -> dict[str, Any]:
        sid = f"sch_{uuid.uuid4().hex[:10]}"
        now = _now_iso()
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO schedules
                (schedule_id, account_id, title, timezone, interval_minutes, next_run_utc, end_at_utc, status, run_count, last_run_slot, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'active', 0, NULL, ?)""",
                (sid, account_id, title.strip()[:120], timezone, max(1, interval_minutes), start_at_utc, end_at_utc, now),
            )
            conn.commit()
        return self.get_schedule(sid, account_id=account_id)

    def get_schedule(self, schedule_id: str, *, account_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM schedules WHERE schedule_id = ?", (schedule_id,)).fetchone()
        if not row:
            raise KeyError("schedule_not_found")
        if row["account_id"] != account_id:
            raise PermissionError("forbidden")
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

    def delete_schedule(self, schedule_id: str, *, account_id: str) -> bool:
        self.get_schedule(schedule_id, account_id=account_id)
        with self._connect() as conn:
            conn.execute("DELETE FROM schedules WHERE schedule_id = ?", (schedule_id,))
            conn.commit()
        return True

    def tick_schedules(self, *, now_utc: str, account_id: str | None = None) -> list[dict[str, Any]]:
        """Execute due schedules once per slot, respecting end_at expiry and cancelled status."""
        now_dt = datetime.fromisoformat(now_utc)
        if now_dt.tzinfo is None:
            now_dt = now_dt.replace(tzinfo=UTC)
        fired: list[dict[str, Any]] = []
        with self._connect() as conn:
            if account_id:
                rows = conn.execute(
                    "SELECT * FROM schedules WHERE status = 'active' AND account_id = ?", (account_id,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM schedules WHERE status = 'active'").fetchall()
            for row in rows:
                next_dt = datetime.fromisoformat(row["next_run_utc"])
                if next_dt.tzinfo is None:
                    next_dt = next_dt.replace(tzinfo=UTC)
                end_dt = datetime.fromisoformat(row["end_at_utc"]) if row["end_at_utc"] else None
                if end_dt and end_dt.tzinfo is None:
                    end_dt = end_dt.replace(tzinfo=UTC)
                if end_dt and now_dt > end_dt:
                    conn.execute("UPDATE schedules SET status = 'expired' WHERE schedule_id = ?", (row["schedule_id"],))
                    continue
                if now_dt >= next_dt:
                    slot = next_dt.isoformat()
                    if row["last_run_slot"] == slot:
                        continue
                    nxt = (next_dt + timedelta(minutes=int(row["interval_minutes"]))).isoformat()
                    new_status = "expired" if (end_dt and datetime.fromisoformat(nxt) > end_dt) else "active"
                    conn.execute(
                        "UPDATE schedules SET run_count = run_count + 1, last_run_slot = ?, next_run_utc = ?, status = ? WHERE schedule_id = ?",
                        (slot, nxt, new_status, row["schedule_id"]),
                    )
                    fired.append({"schedule_id": row["schedule_id"], "slot": slot, "next_run_utc": nxt, "status": new_status})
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
    def export_encrypted_backup(self) -> dict[str, Any]:
        if not self.verify_integrity():
            raise SQLiteIntegrityError("sqlite_integrity_check_failed")
        with self._connect() as conn:
            data = {
                "schema_version": self.SCHEMA_VERSION,
                "exported_at": _now_iso(),
                "schedules": [dict(r) for r in conn.execute("SELECT * FROM schedules").fetchall()],
                "notifications": [dict(r) for r in conn.execute("SELECT * FROM notifications").fetchall()],
                "contains_secrets": False,
            }
        raw = json.dumps(data, sort_keys=True).encode()
        token = self._fernet.encrypt(raw).decode("ascii")
        return {"backup_blob": token, "sha256": hashlib.sha256(raw).hexdigest(), "contains_secrets": False}

    def restore_encrypted_backup(self, backup_blob: str, expected_sha256: str | None = None) -> dict[str, Any]:
        try:
            raw = self._fernet.decrypt(backup_blob.encode("ascii"))
        except (InvalidToken, ValueError) as exc:
            raise SQLiteIntegrityError("invalid_backup_token") from exc
        actual_sha = hashlib.sha256(raw).hexdigest()
        if expected_sha256 and actual_sha != expected_sha256:
            raise SQLiteIntegrityError("backup_sha256_mismatch")
        data = json.loads(raw.decode("utf-8"))
        restored_s = 0
        with self._connect() as conn:
            for s in data.get("schedules", []):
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
            conn.commit()
        return {"restored_schedules": restored_s, "sha256": actual_sha}
