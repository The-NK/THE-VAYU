"""Credential validation stays masked and does not log secret values."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "V" * 36
SECRET = "sk-validate-secret-4411"


def test_credential_validation_omits_secret_values(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii")))
    owner = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    created = owner.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "validate", "secret_value": SECRET},
    )
    assert created.status_code == 200
    credential_id = created.json()["credential_id"]
    offline = owner.post(f"/owner/credentials/{credential_id}/test", json={})
    denied = owner.post(
        f"/owner/credentials/{credential_id}/test",
        json={"simulated_status": 401},
    )
    forbidden = owner.post(
        f"/owner/credentials/{credential_id}/test",
        json={"simulated_status": 403},
    )
    malformed = owner.post(
        f"/owner/credentials/{credential_id}/test",
        json={"simulated_status": 400},
    )
    server = owner.post(
        f"/owner/credentials/{credential_id}/test",
        json={"simulated_status": 500},
    )
    assert offline.status_code == 200
    assert denied.status_code == 200
    assert forbidden.status_code == 200
    assert malformed.status_code == 200
    assert server.status_code == 200
    assert offline.json()["status"] == "configured_unverified"
    assert denied.json()["status"] == "invalid_credentials"
    assert forbidden.json()["status"] == "entitlement_denied"
    assert malformed.json()["status"] == "malformed_response"
    assert server.json()["status"] == "service_unavailable"
    assert SECRET not in offline.text
    assert SECRET not in denied.text
    assert SECRET not in forbidden.text
    assert SECRET not in malformed.text
    assert SECRET not in server.text
    audit = owner.get("/owner/audit")
    assert audit.status_code == 200
    assert SECRET not in audit.text
    assert "credential.tested" in audit.text
