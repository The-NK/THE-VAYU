"""Sensitive markers stay out of the audit log and encrypted stores."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
MARKER = "SENSITIVE-LOG-MARKER-9182"


def test_note_marker_stays_out_of_audit_and_encrypted_stores(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    key = Fernet.generate_key().decode("ascii")
    data = tmp_path / "data"
    client = TestClient(create_app(VayuConfig(data_dir=data, encryption_key=key)))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.patch(
        "/permissions/files.sandbox", headers=headers, json={"granted": True}
    ).status_code == 200
    created = client.post(
        "/notes", headers=headers, json={"title": "Log", "content": MARKER}
    )
    assert created.status_code == 200
    client.post(
        "/commands",
        headers=headers,
        json={"text": f"Write note {MARKER}", "mode": "agent"},
    )
    hits = []
    for path in data.rglob("*"):
        if not path.is_file():
            continue
        raw = path.read_bytes()
        if MARKER.encode() in raw or key.encode() in raw or OWNER_KEY.encode() in raw:
            hits.append(path.relative_to(data).as_posix())
    assert hits
    assert all(path.startswith("sandbox_workspace/") for path in hits)
    audit = (data / "audit_log.jsonl").read_text(encoding="utf-8")
    assert MARKER not in audit
    assert key not in audit
