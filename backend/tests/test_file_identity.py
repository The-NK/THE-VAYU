"""Stable file ids and separate generated copies."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36


@pytest.fixture
def owner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    client = TestClient(app)
    client.headers["Authorization"] = (
        "Bearer " + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    client.patch("/permissions/files.sandbox", json={"granted": True})
    return client, app


def test_file_id_survives_move_and_mutation_resolves_current_path(owner):
    client, app = owner
    root = app.state.vayu.config.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "alpha.txt").write_text("ALPHA", encoding="utf-8")
    listed = client.get("/files/list", params={"pattern": "*.txt"}).json()
    file_id = next(item["file_id"] for item in listed["items"] if item["relpath"] == "alpha.txt")
    preview = client.post(
        "/files/bulk/preview",
        json={"operations": [{"op": "move", "file_id": file_id, "destination": "docs/alpha.txt"}]},
    ).json()
    assert preview["ready_to_execute"] is True
    assert preview["items"][0]["source"] == "alpha.txt"
    assert preview["items"][0]["file_id"] == file_id
    executed = client.post(
        "/files/bulk/execute",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert executed.status_code == 200
    resolved = client.get("/files/resolve", params={"file_id": file_id}).json()
    assert resolved["relpath"] == "docs/alpha.txt"
    again = client.get("/files/list", params={"pattern": "*.txt"}).json()
    moved = next(item for item in again["items"] if item["relpath"] == "docs/alpha.txt")
    assert moved["file_id"] == file_id
    assert (root / "docs" / "alpha.txt").read_text(encoding="utf-8") == "ALPHA"
    assert not (root / "alpha.txt").exists()


def test_generated_copy_stays_separate_until_overwrite_is_approved(owner):
    client, app = owner
    sandbox = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir
    original = client.post(
        "/artifacts/generate",
        json={
            "relative_path": "brief.md",
            "title": "Brief",
            "content": "Original sentence.",
            "format": "md",
        },
    ).json()
    assert original["path"] == "brief.md"
    before = (sandbox / "brief.md").read_bytes()
    copied = client.post(
        "/artifacts/generate",
        json={
            "relative_path": "brief.md",
            "title": "Brief",
            "content": "Revised sentence.",
            "format": "md",
        },
    ).json()
    assert copied["path"] == "brief.generated.md"
    assert copied["separated_from_original"] is True
    assert (sandbox / "brief.md").read_bytes() == before
    assert b"Revised sentence." in (sandbox / "brief.generated.md").read_bytes()
    replaced = client.post(
        "/artifacts/generate",
        json={
            "relative_path": "brief.md",
            "title": "Brief",
            "content": "Approved overwrite.",
            "format": "md",
            "overwrite": True,
        },
    ).json()
    assert replaced["path"] == "brief.md"
    assert replaced["overwritten"] is True
    assert b"Approved overwrite." in (sandbox / "brief.md").read_bytes()
