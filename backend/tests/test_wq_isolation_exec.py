"""Account and device isolation checks for WQ-385 through WQ-391."""

from __future__ import annotations

import hashlib
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "P" * 36
USER_KEY = "Q" * 36


def _world(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    return cfg, app, client


def _pair(client: TestClient, key: str) -> TestClient:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    paired = TestClient(client.app)
    paired.headers["Authorization"] = f"Bearer {token}"
    return paired


def _root(cfg: VayuConfig, account_id: str) -> Path:
    root = cfg.data_dir / "file_grants" / hashlib.sha256(account_id.encode()).hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return root


def test_wq385_owner_lists_only_own_notes_tasks_and_files(tmp_path, monkeypatch):
    cfg, _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    other = _pair(client, USER_KEY)
    assert owner.patch("/permissions/files.sandbox", json={"granted": True}).status_code == 200
    created = owner.post("/notes", json={"title": "Lab", "content": "Sample 7 used 12 mL"})
    assert created.status_code == 200, created.text
    note_id = created.json()["note_id"]
    task = owner.post("/commands", json={"text": "List events", "mode": "ask"})
    assert task.status_code == 200, task.text
    root = _root(cfg, "owner")
    (root / "own.txt").write_text("OWN", encoding="utf-8")
    notes = owner.get("/notes").json()
    assert any(item["note_id"] == note_id for item in notes)
    assert other.get(f"/notes/{note_id}").status_code == 404
    foreign_notes = other.get("/notes").json()
    assert all(item["note_id"] != note_id for item in foreign_notes)
    assert other.get(f"/tasks/{task.json()['task_id']}").status_code == 404
    listed = owner.get("/files/list")
    assert listed.status_code == 200, listed.text
    assert "own.txt" in listed.text
    foreign_files = other.get("/files/list")
    assert "own.txt" not in foreign_files.text
    assert "12 mL" not in other.get("/notes").text


def test_wq386_plan_preview_stores_no_note(tmp_path, monkeypatch):
    _cfg, _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    owner.patch("/permissions/files.sandbox", json={"granted": True})
    planned = owner.post("/commands", json={"text": "Write note isolation-preview", "mode": "plan"})
    assert planned.status_code == 200, planned.text
    body = planned.json()
    assert body["status"] == "planned"
    assert body["account_id"] == "owner"
    assert owner.get("/notes").json() == []


def test_wq387_revoked_device_cannot_start_a_new_action(tmp_path, monkeypatch):
    _cfg, _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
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
    desk = TestClient(client.app)
    desk.headers["Authorization"] = f"Bearer {redeemed.json()['token']}"
    device_id = desk.get("/session/me").json()["device_id"]
    planned = desk.post("/commands", json={"text": "Write note before-revoke", "mode": "plan"})
    assert planned.status_code == 200, planned.text
    assert owner.delete(f"/devices/{device_id}").status_code == 200
    denied = desk.post("/commands", json={"text": "Write note after-revoke", "mode": "agent"})
    assert denied.status_code == 401
    assert desk.get("/session/me").status_code == 401
    assert desk.get("/notes").status_code == 401


def test_wq388_guessed_note_and_token_disclose_no_owner_text(tmp_path, monkeypatch):
    _cfg, _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    other = _pair(client, USER_KEY)
    assert owner.patch("/permissions/files.sandbox", json={"granted": True}).status_code == 200
    created = owner.post("/notes", json={"title": "Private", "content": "owner-only-marker"})
    note_id = created.json()["note_id"]
    guessed = other.get(f"/notes/{note_id}")
    missing = other.get("/notes/note_missing")
    assert guessed.status_code == 404
    assert missing.status_code == 404
    assert guessed.json()["detail"] == missing.json()["detail"]
    assert "owner-only-marker" not in guessed.text
    forged = TestClient(client.app)
    forged.headers["Authorization"] = "Bearer " + ("f" * 48)
    denied = forged.get("/notes")
    assert denied.status_code == 401
    assert "owner-only-marker" not in denied.text


def test_wq389_cancel_after_repair_writes_nothing(tmp_path, monkeypatch):
    cfg, _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
    redeemed = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "desk",
            "platform": "browser",
        },
    ).json()
    desk = TestClient(client.app)
    desk.headers["Authorization"] = f"Bearer {redeemed['token']}"
    device_id = desk.get("/session/me").json()["device_id"]
    assert owner.delete(f"/devices/{device_id}").status_code == 200
    fresh = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
    repaired = client.post(
        "/pairing/redeem",
        json={
            "code": fresh["code"],
            "account_id": "owner",
            "device_name": "desk-again",
            "platform": "browser",
        },
    )
    assert repaired.status_code == 200, repaired.text
    again = TestClient(client.app)
    again.headers["Authorization"] = f"Bearer {repaired.json()['token']}"
    again.patch("/permissions/files.sandbox", json={"granted": True})
    planned = again.post("/commands", json={"text": "Write note after-repair", "mode": "plan"}).json()
    cancelled = again.post(f"/tasks/{planned['task_id']}/cancel")
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    workspace = cfg.data_dir / "sandbox_workspace"
    written = list(workspace.rglob("*.md")) if workspace.exists() else []
    assert written == []
    assert desk.get("/notes").status_code == 401


def test_wq390_stale_token_and_used_challenge_are_refused(tmp_path, monkeypatch):
    _cfg, _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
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
    stale = redeemed.json()["token"]
    desk = TestClient(client.app)
    desk.headers["Authorization"] = f"Bearer {stale}"
    device_id = desk.get("/session/me").json()["device_id"]
    assert owner.delete(f"/devices/{device_id}").status_code == 200
    reused = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "desk-reuse",
            "platform": "browser",
        },
    )
    assert reused.status_code in {401, 403, 409, 410}
    stale_client = TestClient(client.app)
    stale_client.headers["Authorization"] = f"Bearer {stale}"
    assert stale_client.get("/session/me").status_code == 401
    fresh = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
    assert fresh["code"] != challenge["code"]
    repaired = client.post(
        "/pairing/redeem",
        json={
            "code": fresh["code"],
            "account_id": "owner",
            "device_name": "desk-new",
            "platform": "browser",
        },
    )
    assert repaired.status_code == 200, repaired.text
    assert repaired.json()["token"] != stale


def test_wq391_repaired_device_can_read_the_owner_note(tmp_path, monkeypatch):
    _cfg, _app, client = _world(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    assert owner.patch("/permissions/files.sandbox", json={"granted": True}).status_code == 200
    created = owner.post("/notes", json={"title": "Lab", "content": "Sample 7 used 12 mL"}).json()
    challenge = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
    redeemed = client.post(
        "/pairing/redeem",
        json={
            "code": challenge["code"],
            "account_id": "owner",
            "device_name": "desk",
            "platform": "browser",
        },
    ).json()
    desk = TestClient(client.app)
    desk.headers["Authorization"] = f"Bearer {redeemed['token']}"
    device_id = desk.get("/session/me").json()["device_id"]
    assert owner.delete(f"/devices/{device_id}").status_code == 200
    assert desk.get(f"/notes/{created['note_id']}").status_code == 401
    fresh = owner.post("/pairing/challenge", json={"ttl_seconds": 60}).json()
    repaired = client.post(
        "/pairing/redeem",
        json={
            "code": fresh["code"],
            "account_id": "owner",
            "device_name": "desk-new",
            "platform": "browser",
        },
    ).json()
    again = TestClient(client.app)
    again.headers["Authorization"] = f"Bearer {repaired['token']}"
    read = again.get(f"/notes/{created['note_id']}")
    assert read.status_code == 200, read.text
    assert read.json()["content"] == "Sample 7 used 12 mL"
    assert desk.get("/notes").status_code == 401
