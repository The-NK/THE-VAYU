"""Routine source failure, stop, resume, and retry checks for WQ-291 and WQ-293 through WQ-295."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "T" * 36
USER_KEY = "U" * 36
SLOT = "2027-01-02T08:30:00+00:00"


def _client(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, TestClient, dict[str, str], dict[str, str]]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    other = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    }
    return cfg, client, owner, other


def _root(cfg: VayuConfig, account: str = "owner") -> Path:
    root = cfg.data_dir / "file_grants" / hashlib.sha256(account.encode()).hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _routine(client: TestClient, headers: dict[str, str]) -> str:
    created = client.post(
        "/routines",
        headers=headers,
        json={
            "name": "Local summary",
            "trigger": "daily 08:30",
            "command_template": "Generate local summary draft",
        },
    )
    assert created.status_code == 200, created.text
    return created.json()["routine_id"]


def _drafts(cfg: VayuConfig) -> list[Path]:
    folder = _root(cfg) / "routine-drafts"
    if not folder.exists():
        return []
    return sorted(folder.glob("*.md"))


def test_wq291_missing_source_saves_failure_and_waits_before_retry(tmp_path, monkeypatch):
    cfg, client, owner, other = _client(tmp_path, monkeypatch)
    routine_id = _routine(client, owner)
    failed = client.post(
        "/routines/tick",
        headers=owner,
        json={"now_utc": SLOT, "source_path": "sources/summary.txt"},
    )
    assert failed.status_code == 200, failed.text
    run = failed.json()["runs"][0]
    assert run["routine_id"] == routine_id
    assert run["status"] == "failed"
    assert run["error"] == "source_unavailable"
    assert run["completed"] is False
    assert run["artifact"] is None
    assert _drafts(cfg) == []
    waiting = client.post(
        "/routines/tick",
        headers=owner,
        json={"now_utc": "2027-01-02T08:30:30+00:00", "source_path": "sources/summary.txt"},
    )
    assert waiting.json()["runs"][0]["waiting"] is True
    assert waiting.json()["runs"][0]["status"] == "failed"
    hidden = client.post(
        "/routines/tick",
        headers=other,
        json={"now_utc": SLOT, "source_path": "sources/summary.txt"},
    )
    assert hidden.json()["runs"] == []
    assert _drafts(cfg) == []


def test_wq295_retry_after_the_source_returns_writes_one_draft(tmp_path, monkeypatch):
    cfg, client, owner, _other = _client(tmp_path, monkeypatch)
    _routine(client, owner)
    failed = client.post(
        "/routines/tick",
        headers=owner,
        json={"now_utc": SLOT, "source_path": "sources/summary.txt"},
    )
    assert failed.json()["runs"][0]["status"] == "failed"
    source = _root(cfg) / "sources"
    source.mkdir()
    (source / "summary.txt").write_text("Local summary source", encoding="utf-8")
    retry_at = datetime.fromisoformat(failed.json()["runs"][0]["retry_at"])
    later = (retry_at + timedelta(seconds=1)).astimezone(UTC).isoformat()
    recovered = client.post(
        "/routines/tick",
        headers=owner,
        json={"now_utc": later, "source_path": "sources/summary.txt"},
    )
    assert recovered.status_code == 200, recovered.text
    assert recovered.json()["runs"][0]["status"] == "completed"
    drafts = _drafts(cfg)
    assert len(drafts) == 1
    assert drafts[0].read_text(encoding="utf-8") == "Local summary source"
    again = client.post(
        "/routines/tick",
        headers=owner,
        json={"now_utc": later, "source_path": "sources/summary.txt"},
    )
    assert again.json()["runs"][0]["duplicate"] is True
    assert len(_drafts(cfg)) == 1
    paused = client.patch(
        f"/routines/{recovered.json()['runs'][0]['routine_id']}",
        headers=owner,
        json={"status": "paused"},
    )
    assert paused.status_code == 200
    skipped = client.post(
        "/routines/tick",
        headers=owner,
        json={"now_utc": "2027-01-03T08:30:00+00:00", "source_path": "sources/summary.txt"},
    )
    assert skipped.json()["runs"] == []
    assert len(_drafts(cfg)) == 1


def test_wq293_wq294_stop_before_the_draft_and_resume_within_the_deadline(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAUSE_AFTER_ROUTINE_PREPARE", "1")
    cfg, client, owner, other = _client(tmp_path, monkeypatch)
    source = _root(cfg) / "sources"
    source.mkdir()
    (source / "summary.txt").write_text("Prepared summary", encoding="utf-8")
    routine_id = _routine(client, owner)
    prepared = client.post(
        "/routines/tick",
        headers=owner,
        json={"now_utc": SLOT, "source_path": "sources/summary.txt", "deadline_seconds": 600},
    )
    assert prepared.status_code == 200, prepared.text
    assert prepared.json()["runs"][0]["status"] == "prepared"
    assert _drafts(cfg) == []
    denied = client.post(f"/routines/{routine_id}/run/cancel", headers=other)
    assert denied.status_code == 404
    cancelled = client.post(f"/routines/{routine_id}/run/cancel", headers=owner)
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    assert _drafts(cfg) == []
    stopped = client.post(
        f"/routines/{routine_id}/run/resume",
        headers=owner,
        json={"now_utc": "2027-01-02T08:31:00+00:00"},
    )
    assert stopped.status_code == 200, stopped.text
    assert stopped.json()["status"] == "cancelled"
    assert stopped.json()["resumed"] is False
    assert _drafts(cfg) == []

    second = _routine(client, owner)
    held = client.post(
        "/routines/tick",
        headers=owner,
        json={"now_utc": SLOT, "source_path": "sources/summary.txt", "deadline_seconds": 600},
    )
    assert held.json()["runs"][-1]["status"] == "prepared"
    resumed = client.post(
        f"/routines/{second}/run/resume",
        headers=owner,
        json={"now_utc": "2027-01-02T08:32:00+00:00"},
    )
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["resumed"] is True
    assert resumed.json()["status"] == "completed"
    drafts = _drafts(cfg)
    assert len(drafts) == 1
    assert drafts[0].read_text(encoding="utf-8") == "Prepared summary"
    again = client.post(
        f"/routines/{second}/run/resume",
        headers=owner,
        json={"now_utc": "2027-01-02T08:33:00+00:00"},
    )
    assert again.json()["duplicate"] is True
    assert len(_drafts(cfg)) == 1

    third = _routine(client, owner)
    late_hold = client.post(
        "/routines/tick",
        headers=owner,
        json={"now_utc": "2027-01-04T08:30:00+00:00", "source_path": "sources/summary.txt", "deadline_seconds": 1},
    )
    assert late_hold.json()["runs"][-1]["status"] == "prepared"
    expired = client.post(
        f"/routines/{third}/run/resume",
        headers=owner,
        json={"now_utc": "2027-01-04T08:31:00+00:00"},
    )
    assert expired.status_code == 409
    assert expired.json()["detail"] == "routine_deadline_expired"
    assert len(_drafts(cfg)) == 1
