"""Unknown and expired scopes stay denied, and revoke blocks the next sensitive call."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "R" * 36
USER_KEY = "S" * 36
SECRET = "sk-scope-revoke-secret-value"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    client = TestClient(app)
    owner_token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    user_token = client.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    owner = TestClient(app)
    owner.headers["Authorization"] = f"Bearer {owner_token}"
    user = TestClient(app)
    user.headers["Authorization"] = f"Bearer {user_token}"
    return owner, user


def test_unknown_expired_and_revoked_scopes_are_denied(world):
    owner, user = world
    unknown = owner.patch("/permissions/not.a.real.scope", json={"granted": True})
    assert unknown.status_code == 404
    assert "Unknown permission" in unknown.json()["detail"]

    past = (datetime.now(UTC) - timedelta(seconds=5)).isoformat()
    expired = owner.patch(
        "/permissions/files.sandbox",
        json={"granted": True, "expires_at": past},
    )
    assert expired.status_code == 200
    denied = owner.post("/notes", json={"title": "Expired", "content": "after expiry"})
    assert denied.status_code == 403

    granted = owner.patch(
        "/permissions/files.sandbox",
        json={"granted": True, "account_id": "user_b"},
    )
    assert granted.status_code == 200
    created = user.post("/notes", json={"title": "Scoped", "content": "before revoke"})
    assert created.status_code == 200

    user_controls = user.get("/owner/credentials")
    assert user_controls.status_code == 403
    stored = owner.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "scope", "secret_value": SECRET, "models": []},
    )
    assert stored.status_code == 200
    assert user.get("/owner/credentials").status_code == 403
    assert SECRET not in user.get("/models").text

    revoked = owner.patch(
        "/permissions/files.sandbox",
        json={"granted": False, "account_id": "user_b"},
    )
    assert revoked.status_code == 200
    blocked = user.post("/notes", json={"title": "Scoped", "content": "after revoke"})
    assert blocked.status_code == 403
    listed = user.get("/capabilities").json()
    sandbox = next(row for row in listed["tools"] if row["id"] == "files.sandbox")
    assert sandbox["granted"] is False
