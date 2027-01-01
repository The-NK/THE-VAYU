"""Approval binding, expiry, cancel, replay, account isolation, and read-back checks."""

from __future__ import annotations

import hashlib
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "C" * 36
USER_B_KEY = "D" * 36


def _world(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_B_KEY}"}).json()["token"]
    )
    return app, owner, user


def _root(app, account_id: str) -> Path:
    root = app.state.vayu.config.data_dir / "file_grants" / hashlib.sha256(account_id.encode()).hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _preview(client: TestClient, destination: str = "contact-a.txt") -> dict:
    response = client.post(
        "/files/bulk/preview",
        json={"operations": [{"op": "rename", "source": "draft.txt", "destination": destination}]},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_exec055_changed_destination_invalidates_the_old_approval(tmp_path, monkeypatch):
    app, owner, _user = _world(tmp_path, monkeypatch)
    root = _root(app, "owner")
    (root / "draft.txt").write_text("DRAFT", encoding="utf-8")
    preview = _preview(owner, "contact-a.txt")
    revised = owner.post(
        "/files/bulk/revise",
        json={"plan_id": preview["plan_id"], "destination": "contact-b.txt"},
    )
    assert revised.status_code == 200, revised.text
    body = revised.json()
    assert body["previous_payload_hash"] == preview["payload_hash"]
    assert body["payload_hash"] != preview["payload_hash"]
    stale = owner.post(
        "/files/bulk/execute",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert stale.status_code == 409
    assert stale.json()["detail"] == "approval_cancelled"
    assert (root / "draft.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "contact-a.txt").exists()
    assert not (root / "contact-b.txt").exists()


def test_exec056_expired_approval_makes_no_change(tmp_path, monkeypatch):
    app, owner, _user = _world(tmp_path, monkeypatch)
    root = _root(app, "owner")
    (root / "draft.txt").write_text("DRAFT", encoding="utf-8")
    preview = _preview(owner)
    app.state.vayu.file_ops._plans[preview["plan_id"]]["deadline"] = 0
    expired = owner.post(
        "/files/bulk/execute",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert expired.status_code == 409
    assert expired.json()["detail"] == "approval_expired_preview_again"
    assert (root / "draft.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "contact-a.txt").exists()


def test_exec057_cancelled_approval_stays_stopped(tmp_path, monkeypatch):
    app, owner, _user = _world(tmp_path, monkeypatch)
    root = _root(app, "owner")
    (root / "draft.txt").write_text("DRAFT", encoding="utf-8")
    preview = _preview(owner)
    cancelled = owner.post("/files/bulk/cancel", json={"plan_id": preview["plan_id"]})
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["cancelled"] is True
    executed = owner.post(
        "/files/bulk/execute",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert executed.status_code == 409
    assert executed.json()["detail"] == "approval_cancelled"
    assert (root / "draft.txt").exists()
    assert not (root / "contact-a.txt").exists()


def test_exec058_second_submit_does_not_repeat_the_rename(tmp_path, monkeypatch):
    app, owner, _user = _world(tmp_path, monkeypatch)
    root = _root(app, "owner")
    (root / "draft.txt").write_text("DRAFT", encoding="utf-8")
    preview = _preview(owner)
    payload = {
        "plan_id": preview["plan_id"],
        "approval_id": preview["approval_id"],
        "payload_hash": preview["payload_hash"],
    }
    first = owner.post("/files/bulk/execute", json=payload)
    second = owner.post("/files/bulk/execute", json=payload)
    assert first.status_code == 200, first.text
    assert second.status_code == 409
    assert second.json()["detail"] == "approval_already_consumed"
    assert (root / "contact-a.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "draft.txt").exists()


def test_exec059_other_account_cannot_use_the_approval(tmp_path, monkeypatch):
    app, owner, user = _world(tmp_path, monkeypatch)
    root = _root(app, "owner")
    (root / "draft.txt").write_text("DRAFT", encoding="utf-8")
    preview = _preview(owner)
    stolen = user.post(
        "/files/bulk/execute",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert stolen.status_code == 404
    assert "plan_not_found" in str(stolen.json()["detail"])
    assert (root / "draft.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "contact-a.txt").exists()


def test_exec060_approved_rename_reads_back_the_destination(tmp_path, monkeypatch):
    app, owner, _user = _world(tmp_path, monkeypatch)
    root = _root(app, "owner")
    (root / "draft.txt").write_text("DRAFT", encoding="utf-8")
    preview = _preview(owner)
    executed = owner.post(
        "/files/bulk/execute",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert executed.status_code == 200, executed.text
    assert (root / "contact-a.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "draft.txt").exists()
    assert hashlib.sha256((root / "contact-a.txt").read_bytes()).hexdigest() == hashlib.sha256(b"DRAFT").hexdigest()
