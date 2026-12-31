"""AT-109: list, detail, health, and model catalog omit the raw credential."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "N" * 36
SECRET = "sk-synthetic-read-redaction-77"


def test_at109_reads_omit_raw_credential(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    client.headers["Authorization"] = (
        "Bearer " + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "Redaction", "secret_value": SECRET},
    )
    assert added.status_code == 200
    credential_id = added.json()["credential_id"]
    payloads = [
        client.get("/owner/credentials").json(),
        client.get(f"/owner/credentials/{credential_id}").json(),
        client.get("/health").json(),
        client.get("/models").json(),
        client.get("/owner/catalog").json(),
    ]
    for payload in payloads:
        dumped = json.dumps(payload)
        assert SECRET not in dumped
        assert "sk-synthetic-read-redaction-77" not in dumped
    detail = payloads[1]
    assert detail["credential_id"] == credential_id
    assert detail.get("masked_hint")
    missing = client.get("/owner/credentials/crd_missing")
    assert missing.status_code == 404
    assert missing.json()["detail"] == "credential_not_found"
