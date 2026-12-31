"""Provider status keeps configuration, entitlement and inference separate."""

from __future__ import annotations

import secrets
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.router import ProviderRouter


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    key = secrets.token_urlsafe(32)
    monkeypatch.setenv("VAYU_PAIRING_KEY", key)
    app = create_app(
        VayuConfig(
            data_dir=tmp_path,
            encryption_key=Fernet.generate_key().decode("ascii"),
        )
    )
    test_client = TestClient(app)
    token = test_client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    test_client.headers["Authorization"] = f"Bearer {token}"
    return test_client


def test_status_lists_implemented_providers_without_claiming_inference(client):
    body = client.get("/providers/status").json()
    by_id = {row["id"]: row for row in body["providers"]}
    for provider_id in (
        "deterministic_local",
        "openai_compatible",
        "gemini",
        "anthropic",
        "nvidia",
        "openrouter",
        "groq",
        "xai",
        "mistral",
    ):
        assert provider_id in by_id
    local = by_id["deterministic_local"]
    assert local["configuration"] == "configured"
    assert local["inference"] == "local_rules"
    gemini = by_id["gemini"]
    assert gemini["configuration"] == "not_configured"
    assert gemini["authentication"] == "not_checked"
    assert gemini["entitlement"] == "not_checked"
    assert gemini["inference"] == "not_run"
    assert gemini["status"] == "not_configured"
    assert by_id["anthropic"]["status"] == "not_implemented"
    assert by_id["anthropic"]["inference"] == "not_implemented"
    assert by_id["openrouter"]["status"] == "not_implemented"
    assert by_id["nvidia"]["discoverability"] == "discovery_only"
    assert by_id["groq"]["status"] == "not_implemented"
    assert by_id["groq"]["inference"] == "not_implemented"
    assert gemini["discoverability"] == "catalog_only"
    assert gemini["modality"] == "catalog_text_and_vision_unverified"
    groq_check = client.post("/providers/check", json={"provider": "groq"}).json()
    assert groq_check["status"] == "not_implemented"
    assert groq_check["error_kind"] == "not_implemented"
    assert groq_check["inference"] == "not_implemented"
    assert "secret" not in str(body).lower()


def test_unconfigured_check_is_not_reported_as_bad_credentials(client):
    checked = client.post("/providers/check", json={"provider": "gemini"}).json()
    assert checked["ok"] is False
    assert checked["status"] == "not_configured"
    assert checked["error_kind"] == "not_configured"
    assert checked["configuration"] == "not_configured"
    assert checked["inference"] == "not_run"
    assert checked["model"] != "vayu-local-rules-v1"
    assert checked["discoverability"] == "catalog_only"
    assert checked["modality"] == "catalog_text_and_vision_unverified"
    denied = client.post(
        "/providers/check",
        json={"provider": "gemini", "simulated_status": 403},
    ).json()
    unauthorized = client.post(
        "/providers/check",
        json={"provider": "gemini", "simulated_status": 401},
    ).json()
    assert denied["error_kind"] == "entitlement_denied"
    assert denied["entitlement"] == "denied"
    assert denied["authentication"] == "not_checked"
    assert unauthorized["error_kind"] == "invalid_credentials"
    assert unauthorized["authentication"] == "failed"
    assert unauthorized["entitlement"] == "not_checked"


def test_forbidden_status_is_entitlement_not_model_failure():
    router = ProviderRouter()
    kind, _cooldown, message = router.classify_http_error(403, provider="gemini", model="gemini-2.5-flash")
    assert kind.value == "entitlement_denied"
    assert "entitlement" in message.lower()
    unauthorized, _, _ = router.classify_http_error(401, provider="gemini", model="gemini-2.5-flash")
    assert unauthorized.value == "invalid_credentials"


def test_present_key_does_not_claim_live_inference():
    router = ProviderRouter(active_provider="gemini", active_model="gemini-2.5-flash", api_key_configured=True)
    router._configured_providers.add("gemini")
    checked = router.check_connection(provider="gemini")
    assert checked.ok is False
    assert checked.status == "configured_unverified"
    assert checked.inference == "not_run"
    assert checked.authentication == "not_checked"
    assert checked.entitlement == "not_checked"


def test_unsupported_model_and_timeout_stay_distinct():
    router = ProviderRouter()
    missing, _, _ = router.classify_http_error(404, provider="gemini", model="missing-model")
    timeout, _, _ = router.classify_http_error(408, provider="gemini", model="gemini-2.5-flash")
    assert missing.value == "unsupported_model"
    assert timeout.value == "timeout"


def test_enabled_vision_catalog_does_not_accept_image_or_invent_a_description(client):
    app = client.app
    runtime = app.state.vayu
    runtime.vault.discover_env_credentials({"GEMINI_API_KEY": "gm-syn-vision-key-abcdef"})
    runtime.providers.sync_configured_from_vault(runtime.vault)
    for spec in runtime.providers.catalog.values():
        if spec.provider == "gemini":
            spec.enabled = True
    inspected = client.post(
        "/attachments/inspect",
        json={
            "filename": "photo.png",
            "content_type": "image/png",
            "size_bytes": 12,
            "require_vision": True,
            "question": "What is in this image?",
        },
    ).json()
    assert inspected["supported"] is False
    assert inspected["reason"] == "vision_entitlement_unverified"
    assert inspected["inference"] == "not_run"
    asked = client.post("/commands", json={"text": "Describe photo.png", "mode": "ask"}).json()
    assert "Capability mismatch" in asked["summary"]
    assert "no description was generated" in asked["summary"]
    assert "gm-syn-vision-key-abcdef" not in str(inspected) + asked["summary"]


def test_text_fallback_completes_locally_and_vision_does_not(client):
    created = client.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "fallback", "secret_value": "gm-synthetic-fallback-01"},
    )
    assert created.status_code == 200
    text = client.post(
        "/providers/retry",
        json={
            "preferred_model": "gemini-2.5-flash",
            "simulated_status": 504,
            "expression": "2 + 2",
        },
    ).json()
    assert text["ok"] is True
    assert text["fallback_used"] is True
    assert text["fallback_model"] == "vayu-local-rules-v1"
    assert text["result"] == "4"
    assert text["attempts"] == 2
    assert text["paid_called"] is False
    vision = client.post(
        "/providers/retry",
        json={
            "preferred_model": "gemini-2.5-flash",
            "simulated_status": 504,
            "expression": "2 + 2",
            "require_vision": True,
        },
    ).json()
    assert vision["ok"] is False
    assert vision["fallback_used"] is False
    assert vision["result"] is None
    assert vision["reason"] == "no_vision_fallback"


def test_quota_exhaustion_saves_command_without_executing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    key = secrets.token_urlsafe(32)
    monkeypatch.setenv("VAYU_PAIRING_KEY", key)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    runtime = app.state.vayu
    runtime.vault.discover_env_credentials({"GEMINI_API_KEY": "gm-syn-quota-key-abcdef"})
    runtime.providers.sync_configured_from_vault(runtime.vault)
    for spec in runtime.providers.catalog.values():
        if spec.provider == "gemini":
            spec.enabled = True
    quota = client.post(
        "/providers/check",
        json={"provider": "gemini", "simulated_status": 429, "quota_exhausted": True},
    ).json()
    assert quota["error_kind"] == "quota_exhausted"
    before = client.get("/notes").json()
    blocked = client.post(
        "/commands",
        json={"text": "Create note quota-hold with saved only", "mode": "agent"},
    ).json()
    assert blocked["status"] == "blocked"
    assert blocked["context_snapshot"]["quota_checkpoint"] is True
    assert blocked["context_snapshot"]["dispatch_count"] == 0
    assert client.get("/notes").json() == before
    local = client.post("/commands", json={"text": "calculate 2 + 2", "mode": "ask"}).json()
    assert local["status"] == "completed"
    assert "4" in local["summary"]
    assert "gm-syn-quota-key-abcdef" not in str(blocked) + str(quota)
    restarted = TestClient(create_app(cfg))
    fresh = restarted.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    restored = restarted.get(
        f"/tasks/{blocked['task_id']}",
        headers={"Authorization": f"Bearer {fresh}"},
    )
    assert restored.status_code == 200
    assert restored.json()["status"] == "blocked"
    assert restored.json()["context_snapshot"]["quota_checkpoint"] is True


def test_unimplemented_provider_stays_unimplemented_when_a_key_is_stored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    key = secrets.token_urlsafe(32)
    monkeypatch.setenv("VAYU_PAIRING_KEY", key)
    app = create_app(VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii")))
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    secret = "sk-anthropic-syn-key-7788"
    created = client.post(
        "/owner/credentials",
        json={"provider": "anthropic", "label": "unused", "secret_value": secret},
    )
    assert created.status_code == 200
    app.state.vayu.providers.sync_configured_from_vault(app.state.vayu.vault)
    status = client.get("/providers/status").json()
    anthropic = next(row for row in status["providers"] if row["id"] == "anthropic")
    assert anthropic["configured"] is True
    assert anthropic["status"] == "not_implemented"
    assert anthropic["inference"] == "not_implemented"
    checked = client.post(
        "/providers/check",
        json={"provider": "anthropic", "simulated_status": 401},
    ).json()
    assert checked["status"] == "not_implemented"
    assert checked["error_kind"] == "not_implemented"
    assert checked["authentication"] == "not_implemented"
    assert secret not in str(status) + str(checked)


def test_malformed_and_server_errors_stay_distinct_from_credentials():
    router = ProviderRouter()
    malformed, _, malformed_msg = router.classify_http_error(400, provider="gemini", model="gemini-2.5-flash")
    server, _, server_msg = router.classify_http_error(500, provider="gemini", model="gemini-2.5-flash")
    unauthorized, _, _ = router.classify_http_error(401, provider="gemini", model="gemini-2.5-flash")
    denied, _, _ = router.classify_http_error(403, provider="gemini", model="gemini-2.5-flash")
    assert malformed.value == "malformed_response"
    assert server.value == "service_unavailable"
    assert unauthorized.value == "invalid_credentials"
    assert denied.value == "entitlement_denied"
    assert "authentication" in malformed_msg.lower()
    assert "authentication" in server_msg.lower()
