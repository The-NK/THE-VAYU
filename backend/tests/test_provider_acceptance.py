"""Catalog, quota, fallback, budget, and usage acceptance checks."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "D" * 36
USER_KEY = "E" * 36


def _world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii")))
    owner = TestClient(app)
    user = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    return app, owner, user


def test_at121_at122_catalog_refresh_and_vision_limit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _app, owner, _user = _world(tmp_path, monkeypatch)
    before = owner.get("/owner/catalog").json()
    refresh = owner.post("/owner/catalog/refresh").json()
    after = owner.get("/owner/catalog").json()
    assert refresh["status"] == "offline"
    assert refresh["guessed"] is False
    assert refresh["model_count"] == len(before) == len(after)
    assert {item["model_id"] for item in before} == {item["model_id"] for item in after}
    cloud = next(item for item in after if item["model_id"] == "gpt-4o-mini")
    assert cloud["capability_verification"] == "unverified"
    vision = owner.post("/commands", json={"text": "Describe photo.png", "mode": "ask"}).json()
    assert "no description was generated" in vision["summary"]
    selected = owner.app.state.vayu.providers.select_model_for_task(require_vision=True)
    assert selected["error"] == "no_vision_model_configured"


def test_at123_at125_rate_limit_and_unknown_quota(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    app, owner, _user = _world(tmp_path, monkeypatch)
    owner.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "one", "secret_value": "gm-quota-one-1100", "project_group": "proj-alpha"},
    )
    limited = owner.post(
        "/providers/check",
        json={"provider": "gemini", "simulated_status": 429, "retry_after": 30},
    ).json()
    assert limited["error_kind"] == "rate_limited"
    assert limited["retry_after_seconds"] >= 30

    router = app.state.vayu.providers

    def cooled():
        return router.check_connection(provider="gemini")

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = [future.result() for future in [pool.submit(cooled) for _ in range(3)]]
    assert all(item.status == "cooldown" for item in results)
    assert all(item.attempts == 0 for item in results)
    http_cooled = owner.post("/providers/check", json={"provider": "gemini"}).json()
    assert http_cooled["status"] == "cooldown"
    assert http_cooled["attempts"] == 0
    router.classify_http_error(
        429,
        retry_after=40,
        quota_exhausted=True,
        provider="gemini",
        model="gemini-2.5-flash",
        project_id="proj-unknown",
        quota_identity="unknown",
    )
    cooling, remaining = router.is_in_cooldown(
        provider="gemini",
        model="other-model",
        project_id="proj-other",
        quota_identity="unknown",
    )
    assert cooling is True
    assert remaining > 0


def test_at124_shared_project_quota_cools_the_group(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _app, owner, _user = _world(tmp_path, monkeypatch)
    owner.post(
        "/owner/credentials",
        json={
            "provider": "gemini",
            "label": "alpha-1",
            "secret_value": "gm-shared-alpha-2200",
            "project_group": "proj-alpha",
        },
    )
    owner.post(
        "/owner/credentials",
        json={
            "provider": "gemini",
            "label": "alpha-2",
            "secret_value": "gm-shared-alpha-3300",
            "project_group": "proj-alpha",
        },
    )
    exhausted = owner.post(
        "/providers/check",
        json={"provider": "gemini", "simulated_status": 429, "quota_exhausted": True, "retry_after": 60},
    ).json()
    assert exhausted["error_kind"] == "quota_exhausted"
    later = owner.post("/providers/check", json={"provider": "gemini"}).json()
    assert later["status"] == "cooldown"
    assert later["attempts"] == 0


def test_at126_at127_fallback_and_capacity_hold(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _app, owner, _user = _world(tmp_path, monkeypatch)
    owner.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "fallback", "secret_value": "gm-fallback-accept-01"},
    )
    fallback = owner.post(
        "/providers/retry",
        json={"preferred_model": "gemini-2.5-flash", "simulated_status": 504, "expression": "2 + 2"},
    ).json()
    assert fallback["ok"] is True
    assert fallback["fallback_model"] == "vayu-local-rules-v1"
    assert fallback["paid_called"] is False
    assert fallback["result"] == "4"
    for spec in owner.app.state.vayu.providers.catalog.values():
        if spec.provider == "gemini":
            spec.enabled = True
    owner.post(
        "/providers/check",
        json={"provider": "gemini", "simulated_status": 429, "quota_exhausted": True},
    )
    held = owner.post(
        "/commands",
        json={"text": "Create note capacity-hold with saved only", "mode": "agent"},
    ).json()
    assert held["status"] == "blocked"
    assert held["context_snapshot"]["quota_checkpoint"] is True
    assert held["context_snapshot"]["dispatch_count"] == 0


def test_at128_at130_budget_denial_and_usage_privacy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _app, owner, user = _world(tmp_path, monkeypatch)
    owner.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "budget", "secret_value": "gm-budget-accept-4400"},
    )
    before = owner.get("/owner/usage").json()["budget"]
    denied = user.patch("/owner/budget", json={"monthly_limit_usd": 9.0, "per_task_limit_usd": 9.0})
    assert denied.status_code == 403
    assert owner.get("/owner/usage").json()["budget"] == before
    owner.patch("/owner/budget", json={"per_task_limit_usd": 0.0, "hard_stop": True})
    blocked = owner.post("/providers/check", json={"provider": "gemini"}).json()
    assert blocked["status"] == "budget_exceeded"
    phrase = "private-usage-phrase-7711"
    owner.post("/commands", json={"text": f"calculate 3 + 1 {phrase}", "mode": "ask"})
    user.post("/commands", json={"text": "calculate 1 + 1", "mode": "ask"})
    usage = owner.get("/owner/usage")
    assert usage.status_code == 200
    assert phrase not in usage.text
    assert "prompt" not in usage.text.lower()
    assert user.get("/owner/usage").status_code == 403
