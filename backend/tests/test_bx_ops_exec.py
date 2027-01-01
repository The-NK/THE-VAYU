"""Backend checks for quota, workbooks, reminders, routines, backup, and redaction."""

from __future__ import annotations

import zipfile
from decimal import Decimal
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.router import ProviderRouter

OWNER_KEY = "R" * 36
USER_B_KEY = "S" * 36
SECRET = "sk-bx-ops-secret-3301"


def _make(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, object, TestClient, str]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=key)
    app = create_app(cfg)
    return cfg, app, TestClient(app), key


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_bx095_shared_project_quota_does_not_bypass_with_another_key():
    router = ProviderRouter(
        active_provider="openai",
        active_model="gpt-4o-mini",
        api_key_configured=True,
        project_id="proj-alpha",
    )
    kind, cooldown, _message = router.classify_http_error(
        429,
        retry_after=90,
        quota_exhausted=True,
        provider="openai",
        model="gpt-4o-mini",
        project_id="proj-alpha",
        quota_identity="known",
    )
    assert kind.value == "quota_exhausted"
    assert cooldown is not None and cooldown >= 90
    peer, remaining = router.is_in_cooldown(
        provider="openai", model="gpt-4o", project_id="proj-alpha"
    )
    other, _ = router.is_in_cooldown(
        provider="openai", model="gpt-4o", project_id="proj-beta", quota_identity="known"
    )
    assert peer is True and remaining > 0
    assert other is False


def test_bx118_workbook_keeps_formula_and_inert_command_cells(tmp_path, monkeypatch):
    _cfg, app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    exported = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "xlsx",
            "relative_path": "out/bx118",
            "headers": ["Item", "Amount"],
            "rows": [["A", "1.10"], ["B", "2.20"], ["C", "3.30"]],
        },
    )
    assert exported.status_code == 200, exported.text
    body = exported.json()
    assert body["verified"] is True
    workbook = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir / body["path"]
    with zipfile.ZipFile(workbook) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    independent = Decimal("1.10") + Decimal("2.20") + Decimal("3.30")
    assert "<f>SUM(B2:B4)</f>" in sheet
    assert f"<v>{independent}</v>" in sheet
    assert body["totals"]["Amount"] == str(independent)
    rejected = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "xlsx",
            "relative_path": "out/bx118-bad",
            "headers": ["Item", "Amount"],
            "rows": [["A", "1.10"], ["B", "=CMD()"]],
        },
    )
    assert rejected.status_code == 422
    assert "No spreadsheet was written" in rejected.text
    assert not list(app.state.vayu.config.data_dir.rglob("bx118-bad.xlsx"))


def test_bx120_video_request_creates_no_generated_artifact(tmp_path, monkeypatch):
    _cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    frames = client.post(
        "/answer/assist",
        headers=owner,
        json={"task": "creative", "prompt": "analyze frames", "media_kind": "video"},
    )
    assert frames.status_code == 200, frames.text
    result = frames.json()
    assert result["media_status"] == "blocked"
    assert result["rendered_media_created"] is False
    refused = client.post(
        "/artifacts/export",
        headers=owner,
        json={"format": "mp4", "relative_path": "out/clip", "title": "Clip"},
    )
    assert refused.status_code == 422


def test_bx123_reminder_keeps_timezone_and_can_be_cancelled(tmp_path, monkeypatch):
    _cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user = _pair(client, USER_B_KEY)
    client.patch("/permissions/calendar.events", headers=owner, json={"granted": True})
    created = client.post(
        "/commands",
        headers=owner,
        json={
            "text": "Create reminder Study at 2032-02-10T09:00 Asia/Kolkata",
            "mode": "agent",
        },
    ).json()
    assert created["status"] == "completed"
    stored = client.get("/reminders", headers=owner).json()
    assert len(stored) == 1
    assert stored[0]["due_at_utc"] == "2032-02-10T03:30:00+00:00"
    assert stored[0]["timezone"] == "Asia/Kolkata"
    assert stored[0]["status"] == "scheduled"
    reminder_id = stored[0]["reminder_id"]
    again = client.post(
        "/commands",
        headers=owner,
        json={
            "text": "Create reminder Study at 2032-02-10T09:00 Asia/Kolkata",
            "mode": "agent",
        },
    ).json()
    assert again["status"] == "completed"
    assert len(client.get("/reminders", headers=owner).json()) == 1
    foreign = client.post(
        "/commands",
        headers=user,
        json={"text": f"Cancel reminder {reminder_id}", "mode": "agent"},
    ).json()
    assert foreign["status"] == "failed"
    cancelled = client.post(
        "/commands",
        headers=owner,
        json={"text": f"Cancel reminder {reminder_id}", "mode": "agent"},
    ).json()
    assert cancelled["status"] == "completed"
    assert client.get("/reminders", headers=owner).json()[0]["status"] == "cancelled"


def test_bx124_routine_can_be_reviewed_and_disabled(tmp_path, monkeypatch):
    _cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user = _pair(client, USER_B_KEY)
    created = client.post(
        "/routines",
        headers=owner,
        json={
            "name": "Morning list",
            "trigger": "daily 08:30",
            "command_template": "List reminders",
        },
    )
    assert created.status_code == 200, created.text
    routine_id = created.json()["routine_id"]
    listed = client.get("/routines", headers=owner).json()
    assert any(item["routine_id"] == routine_id and item["status"] == "active" for item in listed)
    paused = client.patch(
        f"/routines/{routine_id}", headers=owner, json={"status": "paused"}
    )
    assert paused.status_code == 200, paused.text
    assert paused.json()["status"] == "paused"
    hidden = client.get("/routines", headers=user).json()
    assert hidden == []
    denied = client.patch(
        f"/routines/{routine_id}", headers=user, json={"status": "active"}
    )
    assert denied.status_code == 404


def test_bx125_restart_recovers_the_waiting_task(tmp_path, monkeypatch):
    cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/apps.messaging", headers=owner, json={"granted": True})
    pending = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    restarted = TestClient(create_app(cfg))
    headers = _pair(restarted, OWNER_KEY)
    stored = restarted.get(f"/tasks/{pending['task_id']}", headers=headers)
    assert stored.status_code == 200, stored.text
    assert stored.json()["status"] == "awaiting_confirmation"
    assert restarted.app.state.vayu.tools.sent_messages == []


def test_bx126_deleted_note_stays_gone_until_authorized_restore(tmp_path, monkeypatch):
    cfg, _app, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    note = client.post(
        "/notes", headers=owner, json={"title": "Keep", "content": "backup-body"}
    ).json()
    backup = client.post("/state/backup", headers=owner).json()
    removed = client.delete(f"/notes/{note['note_id']}", headers=owner)
    assert removed.status_code in {200, 204}
    assert client.get("/notes", headers=owner).json() == []
    wrong = client.post(
        "/state/restore",
        headers=owner,
        json={"backup_blob": "not-a-backup", "sha256": "ab" * 32},
    )
    assert wrong.status_code == 422
    assert client.get("/notes", headers=owner).json() == []
    isolated = TestClient(create_app(VayuConfig(data_dir=cfg.data_dir.parent / "isolated", encryption_key=key)))
    restored_owner = _pair(isolated, OWNER_KEY)
    restored = isolated.post(
        "/state/restore",
        headers=restored_owner,
        json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]},
    )
    assert restored.status_code == 200, restored.text
    notes = isolated.get("/notes", headers=restored_owner).json()
    assert any(item["content"] == "backup-body" for item in notes)


def test_bx139_audit_and_diagnostics_omit_the_secret(tmp_path, monkeypatch):
    cfg, _app, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    saved = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "scan", "secret_value": SECRET},
    )
    assert saved.status_code == 200, saved.text
    assert SECRET not in client.get("/audit", headers=owner).text
    assert SECRET not in client.get("/diagnostics", headers=owner).text
    log_path = Path(cfg.audit_log_path)
    if log_path.exists():
        assert SECRET not in log_path.read_text(encoding="utf-8")
    assert key not in client.get("/diagnostics", headers=owner).text


def test_bx140_completed_note_has_an_audit_receipt(tmp_path, monkeypatch):
    _cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    created = client.post(
        "/commands",
        headers=owner,
        json={"text": "Write note ReceiptBound", "mode": "agent"},
    ).json()
    assert created["status"] == "completed"
    audit = client.get("/audit", headers=owner).json()
    blob = str(audit)
    assert "ReceiptBound" in blob or "create_note" in blob
    assert created["task_id"]


def test_bx143_corrupt_checkpoint_fails_closed(tmp_path, monkeypatch):
    cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    ready = client.post("/commands", headers=owner, json={"text": "List events", "mode": "agent"})
    assert ready.status_code == 200
    checkpoint = cfg.data_dir / "state_checkpoint.enc"
    assert checkpoint.exists()
    checkpoint.write_bytes(b"corrupt-checkpoint")
    restarted = TestClient(create_app(cfg))
    blocked = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert blocked.status_code == 503
    assert blocked.json()["detail"] == "checkpoint_recovery_required"
    ready_state = restarted.get("/ready").json()
    assert ready_state.get("checkpoint_ok") is False
    assert checkpoint.read_bytes() == b"corrupt-checkpoint"
