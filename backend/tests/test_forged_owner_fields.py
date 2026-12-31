"""AT-105 and AT-106: forged owner fields and ordinary-user admin calls stay denied."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "R" * 36
USER_KEY = "S" * 36


def test_forged_owner_fields_and_user_admin_calls_stay_denied(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )

    before = owner.get("/owner/credentials").json()["total"]
    forged = user.post(
        "/owner/credentials",
        json={
            "provider": "openai",
            "label": "forged",
            "secret_value": "sk-forged-owner-field-12345",
            "is_owner": True,
            "role": "owner",
        },
    )
    assert forged.status_code == 422
    assert forged.json()["detail"] == "invalid_input"
    assert owner.get("/owner/credentials").json()["total"] == before
    assert "sk-forged-owner-field-12345" not in forged.text

    role_only = user.post(
        "/owner/credentials",
        json={
            "provider": "openai",
            "label": "forged-role",
            "secret_value": "sk-forged-role-field-12345",
            "role": "owner",
        },
    )
    assert role_only.status_code == 422
    assert role_only.json()["detail"] == "invalid_input"
    assert owner.get("/owner/credentials").json()["total"] == before

    plain = user.post(
        "/owner/credentials",
        json={
            "provider": "openai",
            "label": "plain",
            "secret_value": "sk-plain-user-request-12345",
        },
    )
    assert plain.status_code == 403
    assert owner.get("/owner/credentials").json()["total"] == before
    assert "sk-plain-user-request-12345" not in plain.text

    for method, path in [
        ("GET", "/owner/credentials"),
        ("GET", "/owner/catalog"),
        ("GET", "/owner/usage"),
        ("GET", "/owner/audit"),
    ]:
        denied = user.request(method, path)
        assert denied.status_code == 403
    assert user.get("/session/me").json()["role"] == "user"
    assert owner.get("/session/me").json()["role"] == "owner"
