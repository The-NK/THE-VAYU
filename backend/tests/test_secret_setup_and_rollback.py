"""Disposable secret setup and rollback rehearsal. No secret values are asserted."""

from __future__ import annotations

import hashlib
import shutil

import pytest
from cryptography.fernet import Fernet, InvalidToken
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.models.memory import MemoryStore

OWNER_KEY = "O" * 36


def test_missing_production_key_refuses_and_wrong_key_does_not_replace(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    with pytest.raises(RuntimeError, match="VAYU_ENCRYPTION_KEY"):
        create_app(VayuConfig(env="production", data_dir=tmp_path / "prod", encryption_key=None))

    key = Fernet.generate_key().decode("ascii")
    store = tmp_path / "stable"
    app = create_app(VayuConfig(data_dir=store, encryption_key=key))
    app.state.vayu.memory.set_preference("probe", "kept")
    before = (store / "memory_store.json").read_bytes()
    with pytest.raises(InvalidToken):
        MemoryStore(store / "memory_store.json", encryption_key=Fernet.generate_key().decode("ascii"))
    assert (store / "memory_store.json").read_bytes() == before
    restored = MemoryStore(store / "memory_store.json", encryption_key=key)
    assert restored.get_preference("probe").value == "kept"


def test_disposable_copy_keeps_pending_review_and_rejects_incompatible_store(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    key = Fernet.generate_key().decode("ascii")
    source = tmp_path / "source"
    cfg = VayuConfig(data_dir=source, encryption_key=key)
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/permissions/files.sandbox", headers=headers, json={"granted": True})
    note = client.post(
        "/notes", headers=headers, json={"title": "Seed", "content": "draft marker"}
    ).json()
    client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "Keep me",
            "timezone": "UTC",
            "interval_minutes": 30,
            "start_at_utc": "2026-12-30T10:00:00+00:00",
        },
    )
    pending = client.post(
        "/commands",
        headers=headers,
        json={"text": "Delete file notes/missing.md", "mode": "agent"},
    ).json()
    assert pending["status"] == "awaiting_confirmation"
    digest = hashlib.sha256(note["content"].encode()).hexdigest()

    copied = tmp_path / "copy"
    shutil.copytree(source, copied)
    restored = TestClient(create_app(VayuConfig(data_dir=copied, encryption_key=key)))
    fresh = restored.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    again = {"Authorization": f"Bearer {fresh}"}
    notes = restored.get("/notes", headers=again).json()
    assert len(notes) == 1
    assert hashlib.sha256(notes[0]["content"].encode()).hexdigest() == digest
    waiting = restored.get(f"/tasks/{pending['task_id']}", headers=again).json()
    assert waiting["status"] == "awaiting_confirmation"
    assert restored.get("/ready").json()["checkpoint_ok"] is True

    broken = tmp_path / "broken"
    shutil.copytree(source, broken)
    checkpoint = broken / "state_checkpoint.enc"
    raw = Fernet(key.encode("ascii")).decrypt(checkpoint.read_bytes())
    payload = raw.replace(b'"schema_version":1', b'"schema_version":9', 1)
    checkpoint.write_bytes(Fernet(key.encode("ascii")).encrypt(payload))
    before = checkpoint.read_bytes()
    degraded = TestClient(create_app(VayuConfig(data_dir=broken, encryption_key=key)))
    assert degraded.get("/ready").json()["checkpoint_ok"] is False
    assert checkpoint.read_bytes() == before
