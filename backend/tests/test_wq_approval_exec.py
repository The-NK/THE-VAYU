"""Approval digest, expiry, replay, and cancel checks for WQ-377 through WQ-383."""

from __future__ import annotations

import hashlib
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "C" * 36
USER_KEY = "D" * 36


def _world(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    root = cfg.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    (root / "draft.txt").write_text("DRAFT", encoding="utf-8")
    return cfg, app, owner, user, root


def _preview(client: TestClient, destination: str = "final.txt") -> dict:
    response = client.post(
        "/files/bulk/preview",
        json={"operations": [{"op": "rename", "source": "draft.txt", "destination": destination}]},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _execute(client: TestClient, preview: dict):
    return client.post(
        "/files/bulk/execute",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )


def test_wq377_matching_approval_renames_once(tmp_path, monkeypatch):
    _cfg, _app, owner, _user, root = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    assert preview["payload_hash"]
    mismatch = owner.post(
        "/files/bulk/execute",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": "0" * 64,
        },
    )
    assert mismatch.status_code == 409
    assert mismatch.json()["detail"] == "payload_hash_mismatch"
    assert (root / "draft.txt").read_text(encoding="utf-8") == "DRAFT"
    first = _execute(owner, preview)
    second = _execute(owner, preview)
    assert first.status_code == 200, first.text
    assert second.status_code == 409
    assert second.json()["detail"] == "approval_already_consumed"
    assert (root / "final.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "draft.txt").exists()


def test_wq378_approval_preview_renames_nothing(tmp_path, monkeypatch):
    _cfg, _app, owner, _user, root = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    assert preview["ready_to_execute"] is True
    assert preview["valid_for_seconds"] > 0
    assert (root / "draft.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "final.txt").exists()


def test_wq379_expired_or_changed_target_refuses_execution(tmp_path, monkeypatch):
    _cfg, app, owner, _user, root = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    app.state.vayu.file_ops._plans[preview["plan_id"]]["deadline"] = 0
    expired = _execute(owner, preview)
    assert expired.status_code == 409
    assert expired.json()["detail"] == "approval_expired_preview_again"
    fresh = _preview(owner)
    revised = owner.post(
        "/files/bulk/revise",
        json={"plan_id": fresh["plan_id"], "destination": "other.txt"},
    )
    assert revised.status_code == 200, revised.text
    stale = _execute(owner, fresh)
    assert stale.status_code == 409
    assert stale.json()["detail"] == "approval_cancelled"
    assert (root / "draft.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "final.txt").exists()
    assert not (root / "other.txt").exists()


def test_wq380_replayed_or_foreign_approval_changes_nothing(tmp_path, monkeypatch):
    _cfg, _app, owner, user, root = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    stolen = _execute(user, preview)
    assert stolen.status_code == 404
    assert "plan_not_found" in str(stolen.json()["detail"])
    first = _execute(owner, preview)
    replay = _execute(owner, preview)
    assert first.status_code == 200, first.text
    assert replay.status_code == 409
    assert replay.json()["detail"] == "approval_already_consumed"
    assert (root / "final.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "draft.txt").exists()


def test_wq381_cancel_before_execute_leaves_the_source(tmp_path, monkeypatch):
    _cfg, _app, owner, _user, root = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    cancelled = owner.post("/files/bulk/cancel", json={"plan_id": preview["plan_id"]})
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["cancelled"] is True
    executed = _execute(owner, preview)
    assert executed.status_code == 409
    assert executed.json()["detail"] == "approval_cancelled"
    assert (root / "draft.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "final.txt").exists()


def test_wq382_restart_after_cancel_keeps_the_source_and_drops_the_token(tmp_path, monkeypatch):
    cfg, _app, owner, _user, root = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    cancelled = owner.post("/files/bulk/cancel", json={"plan_id": preview["plan_id"]})
    assert cancelled.status_code == 200, cancelled.text
    restarted = TestClient(create_app(cfg))
    restarted.headers["Authorization"] = (
        "Bearer "
        + restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    executed = _execute(restarted, preview)
    assert executed.status_code == 404
    assert "plan_not_found" in str(executed.json()["detail"])
    assert (root / "draft.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "final.txt").exists()


def test_wq383_fresh_preview_still_renames_after_an_expired_approval(tmp_path, monkeypatch):
    _cfg, app, owner, _user, root = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    app.state.vayu.file_ops._plans[preview["plan_id"]]["deadline"] = 0
    expired = _execute(owner, preview)
    assert expired.status_code == 409
    fresh = _preview(owner, "recovered.txt")
    executed = _execute(owner, fresh)
    assert executed.status_code == 200, executed.text
    assert (root / "recovered.txt").read_text(encoding="utf-8") == "DRAFT"
    assert not (root / "draft.txt").exists()
    assert not (root / "final.txt").exists()
