"""Cancellable spend preview and revoked credential selection."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_KEY = "U" * 36
SECRET = "sk-synthetic-wave17-bbbb"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    owner = TestClient(app)
    user = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    return app, owner, user


def test_spend_preview_is_cancellable_and_owner_only(world):
    _app, owner, user = world
    assert user.post(
        "/owner/spend/preview", json={"model_id": "gpt-4o-mini", "tokens": 1000}
    ).status_code == 403
    owner.patch("/owner/budget", json={"preview_threshold_usd": 0.01, "per_task_limit_usd": 0.50})
    preview = owner.post(
        "/owner/spend/preview", json={"model_id": "gpt-4o-mini", "tokens": 100000}
    )
    assert preview.status_code == 200
    body = preview.json()
    assert body["is_estimate"] is True
    assert body["cancellable"] is True
    assert body["started"] is False
    assert body["paid_called"] is False
    assert body["above_threshold"] is True
    assert body["estimated_cost_usd"] > 0
    cancelled = owner.post(f"/owner/spend/preview/{body['preview_id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["cancelled"] is True
    assert cancelled.json()["started"] is False
    usage = owner.get("/owner/usage").json()
    assert usage["estimated_spend_usd"] == 0
    assert usage["budget"]["preview_threshold_usd"] == 0.01


def test_revoked_credential_is_not_selected_for_a_new_task(world):
    app, owner, _user = world
    created = owner.post(
        "/owner/credentials",
        json={
            "provider": "openai",
            "label": "lab",
            "secret_value": SECRET,
            "models": ["gpt-4o-mini"],
        },
    ).json()
    assert SECRET not in str(created)
    before = owner.get("/providers/status").json()
    openai = next(row for row in before["providers"] if row["id"] == "openai_compatible")
    assert openai["configuration"] == "configured"
    revoked = owner.patch(
        f"/owner/credentials/{created['credential_id']}/status",
        json={"status": "revoked", "expected_version": created["version"]},
    )
    assert revoked.status_code == 200
    after = owner.get("/providers/status").json()
    openai = next(row for row in after["providers"] if row["id"] == "openai_compatible")
    assert openai["configuration"] == "not_configured"
    assert openai["inference"] == "not_run"
    assert after["active_provider"] == "deterministic_local"
    with pytest.raises(ValueError, match="preferred_model_unavailable"):
        app.state.vayu.providers.select_model_for_task(preferred_model="gpt-4o-mini")
    task = owner.post("/commands", json={"text": "calculate 2 + 2", "mode": "ask"}).json()
    assert task["status"] == "completed"
    assert task["summary"] == "2 + 2 = 4"
    assert SECRET not in str(task)
