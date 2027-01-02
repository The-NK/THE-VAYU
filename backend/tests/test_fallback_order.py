"""Owner fallback order skips unauthorized cloud models."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "F" * 36


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii")))
    test_client = TestClient(app)
    token = test_client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    test_client.headers["Authorization"] = f"Bearer {token}"
    return test_client


def test_fallback_order_skips_unauthorized_cloud_and_keeps_local_text(client: TestClient):
    current = client.get("/owner/fallback-order").json()
    assert current["fallback_order"] == ["vayu-local-rules-v1"]
    unknown = client.patch("/owner/fallback-order", json={"model_ids": ["missing-model"]})
    assert unknown.status_code == 422
    ordered = client.patch(
        "/owner/fallback-order",
        json={"model_ids": ["gpt-4o-mini", "vayu-local-rules-v1"]},
    )
    assert ordered.status_code == 200
    assert ordered.json()["fallback_order"] == ["gpt-4o-mini", "vayu-local-rules-v1"]
    created = client.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "fallback", "secret_value": "gm-synthetic-fallback-02"},
    )
    assert created.status_code == 200
    fallback = client.post(
        "/providers/retry",
        json={"preferred_model": "gemini-2.5-flash", "simulated_status": 503, "expression": "2 + 2"},
    ).json()
    assert fallback["ok"] is True
    assert fallback["fallback_model"] == "vayu-local-rules-v1"
    assert fallback["skipped"] == ["gpt-4o-mini"]
    assert fallback["paid_called"] is False
    assert fallback["result"] == "4"

    only_cloud = client.patch("/owner/fallback-order", json={"model_ids": ["gpt-4o-mini"]})
    assert only_cloud.status_code == 200
    refused = client.post(
        "/providers/retry",
        json={"preferred_model": "gemini-2.5-flash", "simulated_status": 503, "expression": "2 + 2"},
    ).json()
    assert refused["ok"] is False
    assert refused["reason"] == "fallback_not_authorized"
    assert refused["paid_called"] is False
