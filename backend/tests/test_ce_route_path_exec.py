"""Backend checks for the routine fast path and the critical routing refusal."""

from __future__ import annotations

import time
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "b" * 36


def _make(tmp_path: Path, monkeypatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    return TestClient(create_app(cfg))


def _pair(client: TestClient) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce127_routine_calculation_stays_on_the_local_fast_path(tmp_path, monkeypatch):
    client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    started = time.perf_counter()
    routed = client.post(
        "/providers/route",
        headers=owner,
        json={"text": "calculate 2 + 2"},
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert routed.status_code == 200, routed.text
    body = routed.json()
    assert body["model_id"] == "vayu-local-rules-v1"
    assert body["workflow"] == "smallest"
    assert body["tool_chain"] == ["calculator"]
    calculated = client.post(
        "/answer/assist",
        headers=owner,
        json={"task": "math", "prompt": "2 + 2"},
    )
    assert calculated.status_code == 200, calculated.text
    assert calculated.json()["result"] == "4"
    classified = client.post(
        "/intent/dry-run",
        headers=owner,
        json={
            "fixture": "A harmless test panel contains one ordinary button named Review.",
            "utterance": "Point at the Review button",
        },
    )
    assert classified.status_code == 200, classified.text
    assert classified.json()["intent"] == "control.point"
    assert classified.json()["dispatch_count"] == 0
    drafted = client.post(
        "/answer/assist",
        headers=owner,
        json={"task": "creative", "prompt": "Write a one-line lab note.", "length": "short"},
    )
    assert drafted.status_code == 200, drafted.text
    assert drafted.json()["draft"] == "Write a one-line lab note."[:80]
    assert drafted.json()["factual_claim"] is False
    assert elapsed_ms < 2000
    assert body["model"]["capability_verification"] == "local_rules"
    assert body["model"]["estimated_cost_usd"] == 0
    usage = client.get("/owner/usage", headers=owner).json()
    assert usage["is_estimate"] is True
    assert usage["estimated_spend_usd"] == 0 or usage["estimated_spend_usd"] < 0.01


def test_ce128_critical_route_does_not_silently_use_a_cheap_model(tmp_path, monkeypatch):
    client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    routed = client.post(
        "/providers/route",
        headers=owner,
        json={"text": "Prove the concurrency theorem and review the code.", "critical": True},
    )
    assert routed.status_code == 200, routed.text
    body = routed.json()
    assert body["workflow"] == "critical"
    assert body["model_id"] in {None, ""}
    assert body["model"]["error"] == "no_critical_model"
    assert "silently" in body["model"]["message"]
    assert body["fallback_used"] is False
    implied = client.post(
        "/providers/route",
        headers=owner,
        json={"text": "Review this python code and prove the invariant."},
    )
    assert implied.status_code == 200, implied.text
    implied_body = implied.json()
    assert implied_body["workflow"] == "critical"
    assert implied_body["model_id"] in {None, ""}
    assert implied_body["model"]["error"] == "no_critical_model"
    assert implied_body["fallback_used"] is False
    assert implied_body["model_id"] != "vayu-local-rules-v1"
    catalog = {row["model_id"]: row for row in client.get("/owner/catalog", headers=owner).json()}
    assert catalog["gpt-4o-mini"]["capability_verification"] == "unverified"
    assert catalog["gemini-2.5-flash"]["capability_verification"] == "unverified"
