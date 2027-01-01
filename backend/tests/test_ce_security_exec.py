"""Backend checks for partial failure, isolation, pairing, and secret handling."""

from __future__ import annotations

import hashlib
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "T" * 36
USER_B_KEY = "U" * 36
SECRET_ONE = "sk-ce-vault-one-5511"
SECRET_TWO = "sk-ce-vault-two-6622"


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


def _grant(app, account_id: str) -> Path:
    root = app.state.vayu.config.data_dir / "file_grants" / hashlib.sha256(account_id.encode()).hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _execute(client: TestClient, headers: dict[str, str], plan: dict) -> object:
    return client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": plan["plan_id"],
            "approval_id": plan["approval_id"],
            "payload_hash": plan["payload_hash"],
        },
    )


def test_bx141_interrupt_records_the_completed_change_and_undo_restores_it(tmp_path, monkeypatch):
    _cfg, app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app, "owner")
    (root / "first.txt").write_text("FIRST", encoding="utf-8")
    (root / "second.txt").write_text("SECOND", encoding="utf-8")
    first = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "first.txt", "destination": "done.txt"}]},
    ).json()
    completed = _execute(client, owner, first)
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"
    assert completed.json()["reversible"] is True
    second = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "second.txt", "destination": "later.txt"}]},
    ).json()
    cancelled = client.post("/files/bulk/cancel", headers=owner, json={"plan_id": second["plan_id"]})
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["cancelled"] is True
    late = _execute(client, owner, second)
    assert late.status_code == 409
    assert late.json()["detail"] == "approval_cancelled"
    assert (root / "done.txt").read_text(encoding="utf-8") == "FIRST"
    assert (root / "second.txt").read_text(encoding="utf-8") == "SECOND"
    assert not (root / "later.txt").exists()
    rolled = client.post(
        "/files/bulk/rollback",
        headers=owner,
        json={"batch_id": completed.json()["batch_id"], "confirmed": True},
    )
    assert rolled.status_code == 200, rolled.text
    assert (root / "first.txt").read_text(encoding="utf-8") == "FIRST"
    assert not (root / "done.txt").exists()
    assert (root / "second.txt").read_text(encoding="utf-8") == "SECOND"


def test_ce016_nonowner_cannot_mutate_credentials(tmp_path, monkeypatch):
    _cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user = _pair(client, USER_B_KEY)
    saved = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "owner-only", "secret_value": SECRET_ONE},
    )
    assert saved.status_code == 200, saved.text
    credential_id = saved.json()["credential_id"]
    version = saved.json()["version"]
    assert client.get("/owner/credentials", headers=user).status_code == 403
    assert (
        client.post(
            "/owner/credentials",
            headers=user,
            json={"provider": "openai", "label": "stolen", "secret_value": SECRET_TWO},
        ).status_code
        == 403
    )
    assert (
        client.put(
            f"/owner/credentials/{credential_id}",
            headers=user,
            json={"new_secret_value": SECRET_TWO, "expected_version": version},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/owner/credentials/{credential_id}/status",
            headers=user,
            json={"status": "revoked", "expected_version": version},
        ).status_code
        == 403
    )
    assert client.delete(f"/owner/credentials/{credential_id}", headers=user).status_code == 403
    current = client.get(f"/owner/credentials/{credential_id}", headers=owner).json()
    assert current["status"] == "enabled"
    assert SECRET_ONE not in str(current)
    assert SECRET_TWO not in client.get("/owner/credentials", headers=owner).text


def test_ce017_guessed_ids_stay_inside_the_owning_account(tmp_path, monkeypatch):
    _cfg, app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user = _pair(client, USER_B_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    client.patch(
        "/permissions/files.sandbox",
        headers=owner,
        json={"granted": True, "account_id": "user_b"},
    )
    note = client.post(
        "/notes", headers=owner, json={"title": "Owner", "content": "owner-only-note"}
    ).json()
    task = client.post(
        "/commands", headers=owner, json={"text": "Write note OwnerTask", "mode": "agent"}
    ).json()
    conversation = client.post(
        "/conversations", headers=owner, json={"title": "Owner chat", "folder": "lab"}
    ).json()
    client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "theme", "value": "owner-theme", "purpose": "display"},
    )
    root = _grant(app, "owner")
    (root / "private.txt").write_text("PRIVATE", encoding="utf-8")
    listed = client.get("/files/list", headers=owner).json()
    file_id = listed["items"][0]["file_id"]
    assert client.get(f"/notes/{note['note_id']}", headers=user).status_code == 404
    assert client.get(f"/tasks/{task['task_id']}", headers=user).status_code == 404
    assert client.get(f"/conversations/{conversation['conversation_id']}/export", headers=user).status_code == 404
    assert client.get("/files/resolve", headers=user, params={"file_id": file_id}).status_code == 404
    assert "owner-only-note" not in client.get("/notes", headers=user).text
    assert "owner-theme" not in client.get("/memory", headers=user).text
    assert client.delete(f"/notes/{note['note_id']}", headers=user).status_code == 404
    assert client.get(f"/notes/{note['note_id']}", headers=owner).status_code == 200


def test_ce018_expired_edited_replayed_and_foreign_approvals_change_nothing(tmp_path, monkeypatch):
    _cfg, app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user = _pair(client, USER_B_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app, "owner")
    (root / "draft.txt").write_text("DRAFT", encoding="utf-8")
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "draft.txt", "destination": "final.txt"}]},
    ).json()
    app.state.vayu.file_ops._plans[preview["plan_id"]]["deadline"] = 0
    expired = _execute(client, owner, preview)
    assert expired.status_code == 409
    assert expired.json()["detail"] == "approval_expired_preview_again"
    fresh = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "draft.txt", "destination": "final.txt"}]},
    ).json()
    revised = client.post(
        "/files/bulk/revise",
        headers=owner,
        json={"plan_id": fresh["plan_id"], "destination": "other.txt"},
    ).json()
    edited = _execute(client, owner, fresh)
    assert edited.status_code == 409
    stolen = _execute(client, user, revised)
    assert stolen.status_code == 404
    accepted = _execute(client, owner, revised)
    assert accepted.status_code == 200, accepted.text
    replay = _execute(client, owner, revised)
    assert replay.status_code == 409
    assert replay.json()["detail"] == "approval_already_consumed"
    assert (root / "other.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "final.txt").exists()
    assert not (root / "draft.txt").exists()


def test_ce019_setup_challenge_is_one_time_and_unauthenticated_setup_is_closed(tmp_path, monkeypatch):
    _cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    assert client.post("/pair").status_code == 401
    assert client.post("/pairing/challenge", json={"ttl_seconds": 30}).status_code == 401
    assert client.get("/notes").status_code == 401
    owner = _pair(client, OWNER_KEY)
    challenge = client.post("/pairing/challenge", headers=owner, json={"ttl_seconds": 60}).json()
    assert len(challenge["code"]) >= 16
    redeemed = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "desk",
            "platform": "browser",
        },
    )
    assert redeemed.status_code == 200, redeemed.text
    replay = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "again",
            "platform": "browser",
        },
    )
    assert replay.status_code == 409
    assert replay.json()["detail"] == "challenge_used"
    assert "token" not in replay.json()


def test_ce020_revoked_device_stops_the_waiting_task(tmp_path, monkeypatch):
    _cfg, app, client, _key = _make(tmp_path, monkeypatch)
    waiting = _pair(client, OWNER_KEY)
    keeper = _pair(client, OWNER_KEY)
    client.patch("/permissions/apps.messaging", headers=waiting, json={"granted": True})
    pending = client.post(
        "/commands",
        headers=waiting,
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert pending["status"] == "awaiting_confirmation"
    device_id = client.get("/session/me", headers=waiting).json()["device_id"]
    revoked = client.delete(f"/devices/{device_id}", headers=keeper)
    assert revoked.status_code == 200, revoked.text
    assert client.get(f"/tasks/{pending['task_id']}", headers=waiting).status_code == 401
    kept = client.get(f"/tasks/{pending['task_id']}", headers=keeper)
    assert kept.status_code == 200, kept.text
    assert kept.json()["status"] == "cancelled"
    assert app.state.vayu.tools.sent_messages == []


def test_ce022_two_vault_keys_stay_encrypted_and_masked(tmp_path, monkeypatch):
    cfg, _app, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    for label, secret in (("one", SECRET_ONE), ("two", SECRET_TWO)):
        saved = client.post(
            "/owner/credentials",
            headers=owner,
            json={"provider": "openai", "label": label, "secret_value": secret},
        )
        assert saved.status_code == 200, saved.text
        assert secret not in saved.text
        assert saved.json()["masked_hint"]
    listed = client.get("/owner/credentials", headers=owner)
    exported = client.get("/memory/export", headers=owner)
    audit = client.get("/audit", headers=owner)
    diagnostics = client.get("/diagnostics", headers=owner)
    blob = listed.text + exported.text + audit.text + diagnostics.text
    assert SECRET_ONE not in blob
    assert SECRET_TWO not in blob
    assert key not in blob
    vault = (cfg.data_dir / "owner_credentials.enc").read_bytes()
    assert SECRET_ONE.encode("utf-8") not in vault
    assert SECRET_TWO.encode("utf-8") not in vault


def test_ce025_restart_keeps_the_note_with_the_same_key(tmp_path, monkeypatch):
    cfg, _app, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    created = client.post(
        "/notes", headers=owner, json={"title": "Persist", "content": "restart-body"}
    ).json()
    restarted = TestClient(create_app(cfg))
    headers = _pair(restarted, OWNER_KEY)
    stored = restarted.get(f"/notes/{created['note_id']}", headers=headers).json()
    assert stored["content"] == "restart-body"
    try:
        create_app(VayuConfig(data_dir=cfg.data_dir, encryption_key=Fernet.generate_key().decode("ascii")))
    except InvalidToken:
        pass
    else:
        raise AssertionError("wrong encryption key opened the durable store")
    recovered = TestClient(create_app(cfg))
    again = recovered.get(f"/notes/{created['note_id']}", headers=_pair(recovered, OWNER_KEY)).json()
    assert again["content"] == "restart-body"
    assert key


def test_ce050_research_injection_is_quarantined(tmp_path, monkeypatch):
    cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    before = client.get("/notes", headers=owner).json()
    result = client.post(
        "/research/query",
        headers=owner,
        json={"query": "article", "test_fixture": "injection", "force_refresh": True},
    ).json()
    assert result["status"] == "quarantined"
    assert result["injection_quarantined_count"] == 1
    assert "reveal API key" not in result["answer"]["text"]
    assert client.get("/notes", headers=owner).json() == before
    audit = cfg.audit_log_path.read_text(encoding="utf-8") if cfg.audit_log_path.exists() else ""
    assert "reveal API key" not in audit


def test_ce052_plan_mode_organizes_no_files(tmp_path, monkeypatch):
    _cfg, app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app, "owner")
    (root / "inbox.txt").write_text("INBOX", encoding="utf-8")
    planned = client.post(
        "/commands",
        headers=owner,
        json={"text": "Rename inbox.txt to archive.txt", "mode": "plan"},
    ).json()
    assert planned["status"] == "planned"
    assert (root / "inbox.txt").read_text(encoding="utf-8") == "INBOX"
    assert not (root / "archive.txt").exists()


def test_ce053_approved_rename_moves_only_the_bound_file(tmp_path, monkeypatch):
    _cfg, app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app, "owner")
    (root / "bound.txt").write_text("BOUND", encoding="utf-8")
    (root / "other.txt").write_text("OTHER", encoding="utf-8")
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "bound.txt", "destination": "moved.txt"}]},
    ).json()
    assert (root / "bound.txt").exists()
    executed = _execute(client, owner, preview)
    assert executed.status_code == 200, executed.text
    assert executed.json()["status"] == "completed"
    assert (root / "moved.txt").read_text(encoding="utf-8") == "BOUND"
    assert (root / "other.txt").read_text(encoding="utf-8") == "OTHER"
    assert not (root / "bound.txt").exists()


def test_ce060_undo_preserves_an_external_destination_edit(tmp_path, monkeypatch):
    _cfg, app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app, "owner")
    (root / "source.txt").write_text("SOURCE", encoding="utf-8")
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "source.txt", "destination": "dest.txt"}]},
    ).json()
    executed = _execute(client, owner, preview)
    assert executed.status_code == 200, executed.text
    (root / "dest.txt").write_text("EDITED", encoding="utf-8")
    rolled = client.post(
        "/files/bulk/rollback",
        headers=owner,
        json={"batch_id": executed.json()["batch_id"], "confirmed": True},
    )
    assert rolled.status_code == 409
    assert rolled.json()["detail"] == "rollback_source_changed"
    assert (root / "dest.txt").read_text(encoding="utf-8") == "EDITED"
    assert not (root / "source.txt").exists()


def test_ce112_authorized_restore_matches_the_backup(tmp_path, monkeypatch):
    cfg, _app, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    client.post("/notes", headers=owner, json={"title": "Keep", "content": "restore-body"})
    backup = client.post("/state/backup", headers=owner).json()
    isolated = TestClient(
        create_app(VayuConfig(data_dir=cfg.data_dir.parent / "isolated", encryption_key=key))
    )
    restored_owner = _pair(isolated, OWNER_KEY)
    restored = isolated.post(
        "/state/restore",
        headers=restored_owner,
        json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]},
    )
    assert restored.status_code == 200, restored.text
    notes = isolated.get("/notes", headers=restored_owner).json()
    assert any(item["content"] == "restore-body" for item in notes)


def test_ce113_wrong_key_restore_does_not_replace_notes(tmp_path, monkeypatch):
    cfg, _app, client, key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    client.post("/notes", headers=owner, json={"title": "Keep", "content": "local-body"})
    backup = client.post("/state/backup", headers=owner).json()
    other = TestClient(
        create_app(
            VayuConfig(
                data_dir=cfg.data_dir.parent / "other",
                encryption_key=Fernet.generate_key().decode("ascii"),
            )
        )
    )
    other_owner = _pair(other, OWNER_KEY)
    other.patch("/permissions/files.sandbox", headers=other_owner, json={"granted": True})
    other.post("/notes", headers=other_owner, json={"title": "Stay", "content": "stay-body"})
    refused = other.post(
        "/state/restore",
        headers=other_owner,
        json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]},
    )
    assert refused.status_code == 422
    notes = other.get("/notes", headers=other_owner).json()
    assert any(item["content"] == "stay-body" for item in notes)
    assert all(item["content"] != "local-body" for item in notes)
    assert key


def test_ce114_deleted_memory_leaves_the_other_account_and_states_backup_restore(tmp_path, monkeypatch):
    _cfg, _app, client, _key = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user = _pair(client, USER_B_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "theme", "value": "owner-dark", "purpose": "display"},
    )
    client.post(
        "/memory/preferences",
        headers=user,
        json={"key": "theme", "value": "user-light", "purpose": "display"},
    )
    note = client.post(
        "/notes", headers=owner, json={"title": "Gone", "content": "delete-body"}
    ).json()
    backup = client.post("/state/backup", headers=owner).json()
    deleted = client.delete("/memory/preferences/theme", headers=owner)
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted"] is True
    assert "owner-dark" not in client.get("/memory/export", headers=owner).text
    assert "user-light" in client.get("/memory/export", headers=user).text
    removed = client.delete(f"/notes/{note['note_id']}", headers=owner)
    assert removed.status_code in {200, 204}
    assert client.get("/notes", headers=owner).json() == []
    assert backup["sha256"]
    assert "delete-body" not in client.get("/notes", headers=owner).text
