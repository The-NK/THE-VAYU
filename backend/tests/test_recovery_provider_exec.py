"""Rate-limit, credential failure, timeout stage, and unavailable-model checks."""

from __future__ import annotations

import time

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "W" * 36


def _app(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", "user_b:" + "X" * 36)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return app, client


def test_exec037_retry_waits_for_the_server_interval(tmp_path, monkeypatch):
    _app_obj, client = _app(tmp_path, monkeypatch)
    client.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "limit", "secret_value": "gm-retry-after-1100"},
    )
    limited = client.post(
        "/providers/check",
        json={"provider": "gemini", "simulated_status": 429, "retry_after": 2},
    ).json()
    assert limited["error_kind"] == "rate_limited"
    assert limited["retry_after_seconds"] >= 2
    early = client.post("/providers/backoff", json={"delay_ms": 50, "retry_after_ms": 200})
    assert early.status_code == 422
    assert early.json()["detail"] == "retry_before_server_interval"
    before = time.monotonic()
    scheduled = client.post("/providers/backoff", json={"delay_ms": 80, "retry_after_ms": 50}).json()
    assert scheduled["state"] == "scheduled"
    assert scheduled["due_mono"] >= scheduled["scheduled_mono"]
    assert scheduled["scheduled_mono"] >= before
    cooled = client.post("/providers/check", json={"provider": "gemini"}).json()
    assert cooled["status"] == "cooldown"
    assert cooled["attempts"] == 0
    client.post("/providers/backoff/cancel")
    for _ in range(4):
        client.post("/providers/backoff", json={"delay_ms": 2000})
        client.post("/providers/backoff/cancel")
    capped = client.get("/providers/backoff").json()
    assert capped["attempts"] <= 3
    assert capped["calls"] == 0


def test_exec038_shared_quota_does_not_cycle_credentials(tmp_path, monkeypatch):
    _app_obj, client = _app(tmp_path, monkeypatch)
    first = client.post(
        "/owner/credentials",
        json={
            "provider": "gemini",
            "label": "one",
            "secret_value": "gm-shared-one-2200",
            "project_group": "proj-shared",
        },
    ).json()
    second = client.post(
        "/owner/credentials",
        json={
            "provider": "gemini",
            "label": "two",
            "secret_value": "gm-shared-two-3300",
            "project_group": "proj-shared",
        },
    ).json()
    exhausted = client.post(
        "/providers/check",
        json={"provider": "gemini", "simulated_status": 429, "quota_exhausted": True, "retry_after": 60},
    ).json()
    assert exhausted["error_kind"] == "quota_exhausted"
    later = client.post("/providers/check", json={"provider": "gemini"}).json()
    assert later["status"] == "cooldown"
    assert later["attempts"] == 0
    listed = {item["credential_id"]: item for item in client.get("/owner/credentials").json()["items"]}
    assert listed[first["credential_id"]]["status"] == "enabled"
    assert listed[second["credential_id"]]["status"] == "enabled"
    assert "gm-shared-one-2200" not in str(listed)
    assert "gm-shared-two-3300" not in str(listed)


def test_exec039_invalid_credential_is_disabled_without_retry(tmp_path, monkeypatch):
    app, client = _app(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "bad", "secret_value": "gm-invalid-auth-4400", "models": ["gemini-2.5-flash"]},
    ).json()
    enabled = client.patch("/owner/catalog/gemini-2.5-flash", json={"enabled": True})
    assert enabled.status_code == 200, enabled.text
    failed = client.post(
        f"/owner/credentials/{added['credential_id']}/test",
        json={"simulated_status": 401},
    ).json()
    assert failed["status"] == "invalid_credentials"
    current = client.get(f"/owner/credentials/{added['credential_id']}").json()
    assert current["status"] == "disabled"
    assert app.state.vayu.vault.get_enabled_secret("gemini") is None
    again = client.post(
        f"/owner/credentials/{added['credential_id']}/test",
        json={"simulated_status": 401},
    ).json()
    assert again["status"] == "invalid_credentials"
    assert client.get(f"/owner/credentials/{added['credential_id']}").json()["status"] == "disabled"
    assert "gm-invalid-auth-4400" not in str(failed) + str(current) + str(again)


def test_exec040_overload_falls_back_within_the_attempt_cap(tmp_path, monkeypatch):
    _app_obj, client = _app(tmp_path, monkeypatch)
    client.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "overload", "secret_value": "gm-overload-5500"},
    )
    first = client.post(
        "/providers/retry",
        json={"preferred_model": "gemini-2.5-flash", "simulated_status": 503, "expression": "3 + 4"},
    ).json()
    assert first["ok"] is True
    assert first["fallback_model"] == "vayu-local-rules-v1"
    assert first["attempts"] == 2
    assert first["attempts"] <= 2
    assert first["paid_called"] is False
    assert first["result"] == "7"
    scheduled = client.post("/providers/backoff", json={"delay_ms": 60}).json()
    assert scheduled["attempts"] == 1
    client.post("/providers/backoff/cancel")
    assert client.get("/providers/backoff").json()["calls"] == 0


def test_exec041_closed_provider_stage_recovers_once(tmp_path, monkeypatch):
    app, client = _app(tmp_path, monkeypatch)
    client.app = app
    started = client.post(
        "/providers/stage",
        json={"task_id": "task-partial", "partial": "half of the answer"},
    )
    assert started.status_code == 200, started.text
    closed = client.post("/providers/stage/close", json={"task_id": "task-partial"}).json()
    assert closed["stage"] == "interrupted"
    assert closed["partial"] == "half of the answer"
    first = client.post("/providers/stage/recover", json={"task_id": "task-partial"}).json()
    second = client.post("/providers/stage/recover", json={"task_id": "task-partial"}).json()
    assert first["partial"] == "half of the answer"
    assert first["applied"] == 1
    assert second["applied"] == 1
    assert second["duplicate_side_effect"] is False
    assert second["partial"] == first["partial"]
    other = TestClient(client.app)
    other.headers["Authorization"] = (
        "Bearer " + other.post("/pair", headers={"Authorization": "Bearer " + "X" * 36}).json()["token"]
    )
    hidden = other.post("/providers/stage/recover", json={"task_id": "task-partial"})
    assert hidden.status_code == 404
    assert "half of the answer" not in hidden.text


def test_exec042_unavailable_models_return_a_resumable_blocker(tmp_path, monkeypatch):
    app, client = _app(tmp_path, monkeypatch)
    app.state.vayu.providers.catalog["vayu-local-rules-v1"].enabled = False
    blocked = client.post("/providers/route", json={"text": "Name one primary color."})
    assert blocked.status_code == 200, blocked.text
    body = blocked.json()
    assert body["error"] == "all_candidates_unavailable"
    assert body["resumable"] is True
    assert body["fabricated"] is False
    status = client.get("/providers/status").json()
    assert status["last_route_blocker"]["error"] == "all_candidates_unavailable"
    app.state.vayu.providers.catalog["vayu-local-rules-v1"].enabled = True
    resumed = client.post("/providers/route", json={"text": "Name one primary color."}).json()
    assert resumed["model_id"] == "vayu-local-rules-v1"
    assert resumed.get("error") is None
