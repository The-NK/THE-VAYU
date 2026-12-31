"""Provider classification, tool listing and permission audit bounds."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.router import ProviderRouter

OWNER_KEY = "T" * 36


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii")))
    test_client = TestClient(app)
    token = test_client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    test_client.headers["Authorization"] = f"Bearer {token}"
    return test_client


def test_provider_errors_and_routes_stay_distinct(client: TestClient):
    router = ProviderRouter()
    unauthorized, _, _ = router.classify_http_error(401, provider="gemini", model="gemini-2.5-flash")
    missing, _, _ = router.classify_http_error(404, provider="gemini", model="missing-model")
    quota, _, _ = router.classify_http_error(
        429, provider="gemini", model="gemini-2.5-flash", quota_exhausted=True
    )
    unavailable, _, _ = router.classify_http_error(503, provider="gemini", model="gemini-2.5-flash")
    assert unauthorized.value == "invalid_credentials"
    assert missing.value == "unsupported_model"
    assert quota.value == "quota_exhausted"
    assert unavailable.value == "service_unavailable"

    vision = client.post("/providers/route", json={"text": "describe this photo", "require_vision": True}).json()
    assert vision["model"]["selected"] is None
    assert vision["model"]["error"] == "no_vision_model_configured"

    created = client.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "fallback", "secret_value": "gm-synthetic-fallback-03"},
    )
    assert created.status_code == 200
    fallback = client.post(
        "/providers/retry",
        json={"preferred_model": "gemini-2.5-flash", "simulated_status": 503, "expression": "2 + 2"},
    ).json()
    assert fallback["ok"] is True
    assert fallback["fallback_used"] is True
    assert fallback["paid_called"] is False
    status = client.get("/providers/status").json()
    assert status["active_provider"] == "deterministic_local"


def test_tools_permissions_and_audit_stay_bounded(client: TestClient):
    caps = client.get("/capabilities").json()
    tools = {row["id"]: row for row in caps["tools"]}
    assert tools["files.sandbox"]["label"]
    assert tools["files.sandbox"]["operations"] == ["read", "write"]
    assert tools["files.sandbox"]["granted"] is False
    assert tools["desktop.control"]["status"] == "unavailable"
    modes = {row["id"]: row["side_effects"] for row in caps["modes"]}
    assert modes["ask"] == "read_only"
    assert modes["agent"] == "policy_gated"

    denied = client.post("/notes", json={"title": "Bound", "content": "before grant"})
    assert denied.status_code == 403

    granted = client.patch("/permissions/files.sandbox", json={"granted": True})
    assert granted.status_code == 200
    audit = client.get("/audit").json()
    assert any(row["action_type"] == "permission.update" for row in audit)
    created = client.post("/notes", json={"title": "Bound", "content": "after grant"})
    assert created.status_code == 200

    revoked = client.patch("/permissions/files.sandbox", json={"granted": False})
    assert revoked.status_code == 200
    blocked = client.post("/notes", json={"title": "Bound", "content": "after revoke"})
    assert blocked.status_code == 403
    listed = client.get("/capabilities").json()
    sandbox = next(row for row in listed["tools"] if row["id"] == "files.sandbox")
    assert sandbox["granted"] is False
