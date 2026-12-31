"""Search providers stay visible, and credential errors stay distinct."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "S" * 36
SECRET = "tvly-synthetic-status-4411"


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii")))
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def test_search_providers_are_listed_without_claiming_live_search(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    client = _client(tmp_path, monkeypatch)
    before = {row["id"]: row for row in client.get("/providers/status").json()["providers"]}
    assert before["tavily"]["status"] == "not_configured"
    assert before["brave"]["status"] == "not_configured"
    assert before["tavily"]["authentication"] == "not_checked"
    assert before["tavily"]["inference"] == "not_run"
    added = client.post(
        "/owner/credentials",
        json={"provider": "tavily", "label": "search", "secret_value": SECRET},
    )
    assert added.status_code == 200
    client.app.state.vayu.providers.sync_configured_from_vault(client.app.state.vayu.vault)
    after = {row["id"]: row for row in client.get("/providers/status").json()["providers"]}
    assert after["tavily"]["configured"] is True
    assert after["tavily"]["status"] == "configured_unverified"
    assert after["tavily"]["authentication"] == "not_checked"
    assert after["tavily"]["entitlement"] == "not_checked"
    assert after["tavily"]["inference"] == "not_run"
    assert after["brave"]["status"] == "not_configured"
    checked = client.post("/providers/check", json={"provider": "tavily"}).json()
    assert checked["status"] == "configured_unverified"
    assert checked["configuration"] == "configured"
    assert checked["inference"] == "not_run"
    assert "live search" in checked["message"].lower()
    research = next(row for row in client.get("/research/providers").json()["providers"] if row["id"] == "tavily")
    assert research["configured"] is True
    assert "Authentication was not checked" in research["notes"]
    assert SECRET not in str(after) + str(checked) + str(research)


def test_credential_and_troubleshoot_errors_stay_distinct(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    client = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "errors", "secret_value": SECRET},
    )
    credential_id = added.json()["credential_id"]
    with caplog.at_level(logging.DEBUG):
        denied = client.post(
            f"/owner/credentials/{credential_id}/test",
            json={"simulated_status": 401},
        )
        forbidden = client.post(
            f"/owner/credentials/{credential_id}/test",
            json={"simulated_status": 403},
        )
        limited = client.post(
            f"/owner/credentials/{credential_id}/test",
            json={"simulated_status": 429},
        )
        quota = client.post(
            f"/owner/credentials/{credential_id}/test",
            json={"simulated_status": 429, "quota_exhausted": True},
        )
    assert denied.json()["status"] == "invalid_credentials"
    assert forbidden.json()["status"] == "entitlement_denied"
    assert limited.json()["status"] == "rate_limited"
    assert quota.json()["status"] == "quota_exhausted"
    assert SECRET not in denied.text + forbidden.text + limited.text + quota.text
    assert SECRET not in caplog.text
    audit = client.get("/owner/audit").text
    assert SECRET not in audit

    cases = {
        "HTTP 401 unauthorized": "invalid_credentials",
        "invalid api key": "invalid_credentials",
        "HTTP 403 forbidden": "entitlement_denied",
        "entitlement denied": "entitlement_denied",
        "HTTP 403 permission denied by the OS": "permission_boundary",
        "HTTP 429 rate limit": "rate_limited",
        "quota exhausted": "quota_exhausted",
    }
    for text, cause in cases.items():
        result = client.post(
            "/answer/assist",
            json={"task": "troubleshoot", "prompt": "diagnose", "error_text": text},
        ).json()
        assert result["probable_cause"] == cause
        assert result["requests_raw_secret"] is False
        assert SECRET not in str(result)
        if cause in {"invalid_credentials", "entitlement_denied"}:
            assert "paste" in result["next_step"].lower()
