"""Shareable copies redact personal markers only when requested."""

from __future__ import annotations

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


def test_share_copy_redacts_only_when_requested(owner):
    client, app = owner
    source = (
        "Brief for the team.\n"
        "Author: Ada Lovelace\n"
        "Email: ada@example.test\n"
        "Phone: 555-010-2233\n"
        "Keep the quoted plan.\n"
    )
    created = client.post(
        "/artifacts/export",
        json={"format": "md", "relative_path": "share-source", "title": "Share", "content": source},
    )
    assert created.status_code == 200
    workspace = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir
    original = (workspace / "share-source.md").read_text(encoding="utf-8")

    kept = client.post(
        "/artifacts/share",
        json={
            "source_path": "share-source.md",
            "target_path": "share-kept.md",
            "redact_personal": False,
        },
    ).json()
    assert kept["redact_personal"] is False
    assert kept["removed"] == []
    assert kept["original_unchanged"] is True
    kept_text = (workspace / "share-kept.md").read_text(encoding="utf-8")
    assert "ada@example.test" in kept_text
    assert "555-010-2233" in kept_text
    assert "Ada Lovelace" in kept_text

    redacted = client.post(
        "/artifacts/share",
        json={
            "source_path": "share-source.md",
            "target_path": "share-redacted.md",
            "redact_personal": True,
        },
    ).json()
    assert redacted["redact_personal"] is True
    assert set(redacted["removed"]) == {"email", "phone", "author_line"}
    assert redacted["original_unchanged"] is True
    redacted_text = (workspace / "share-redacted.md").read_text(encoding="utf-8")
    assert "ada@example.test" not in redacted_text
    assert "555-010-2233" not in redacted_text
    assert "Ada Lovelace" not in redacted_text
    assert "Keep the quoted plan." in redacted_text
    assert (workspace / "share-source.md").read_text(encoding="utf-8") == original
