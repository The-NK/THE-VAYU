"""Quota stays separate from credential presence, and capacity waits stay bounded."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.router import ProviderRouter

OWNER_KEY = "O" * 36
USER_KEY = "U" * 36


def test_configured_key_is_not_quota_success_and_shared_quota_cools_peers():
    router = ProviderRouter(
        active_provider="gemini",
        active_model="gemini-2.5-flash",
        api_key_configured=True,
        project_id="proj-alpha",
    )
    router._configured_providers.add("gemini")
    checked = router.check_connection(provider="gemini")
    assert checked.status == "configured_unverified"
    assert checked.inference == "not_run"
    assert checked.ok is False

    kind, cooldown, _message = router.classify_http_error(
        429,
        retry_after=120,
        quota_exhausted=True,
        provider="openai",
        model="gpt-4o-mini",
        project_id="proj-alpha",
        quota_identity="known",
    )
    assert kind.value == "quota_exhausted"
    assert cooldown is not None and 120 <= cooldown <= 132
    peer, remaining = router.is_in_cooldown(
        provider="openai", model="gpt-4o", project_id="proj-alpha"
    )
    other, _ = router.is_in_cooldown(
        provider="openai", model="gpt-4o", project_id="proj-beta", quota_identity="known"
    )
    assert peer is True and remaining > 0
    assert other is False


def test_rate_limit_wait_honors_retry_after_with_bounded_jitter():
    router = ProviderRouter()
    kind, cooldown, _message = router.classify_http_error(
        429, retry_after=60, provider="gemini", model="gemini-2.5-flash"
    )
    assert kind.value == "rate_limited"
    assert cooldown is not None and 60 <= cooldown <= 66


def test_project_slots_refuse_a_fifth_parallel_worker():
    router = ProviderRouter()
    router.max_concurrency_per_project = 4
    assert all(router.try_acquire_project_slot("proj-alpha") for _ in range(4))
    assert router.try_acquire_project_slot("proj-alpha") is False
    router.release_project_slot("proj-alpha")
    assert router.try_acquire_project_slot("proj-alpha") is True


def test_project_group_stays_on_the_owner_credential_list(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    client = TestClient(
        create_app(
            VayuConfig(
                data_dir=tmp_path,
                encryption_key=Fernet.generate_key().decode("ascii"),
            )
        )
    )
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    user = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    }
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "gemini",
            "label": "quota-probe",
            "secret_value": "gm-syn-quota-meta-abcdef",
            "project_group": "proj-secret-group",
            "quota_identity": "known",
        },
    )
    assert added.status_code == 200
    assert "gm-syn-quota-meta-abcdef" not in added.text
    listed = client.get("/owner/credentials", headers=owner)
    assert listed.status_code == 200
    assert "proj-secret-group" in listed.text
    assert client.get("/owner/credentials", headers=user).status_code == 403
    assert "proj-secret-group" not in client.get("/models", headers=user).text
    assert "proj-secret-group" not in client.get("/providers/status", headers=user).text
    assert "proj-secret-group" not in client.get("/diagnostics", headers=user).text
