"""Budget denial, unknown price, settlement, reservation, and free fallback checks."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36


def _client(tmp_path, monkeypatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def _paid_ready(client: TestClient) -> None:
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "paid", "secret_value": "sk-budget-openai-1100", "models": ["gpt-4o-mini"]},
    )
    assert added.status_code == 200, added.text
    enabled = client.patch("/owner/catalog/gpt-4o-mini", json={"enabled": True})
    assert enabled.status_code == 200, enabled.text


def test_exec043_unapproved_paid_dispatch_makes_no_billed_request(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _paid_ready(client)
    fallback = client.get("/owner/spend/fallback").json()
    assert fallback["authorized"] is False
    denied = client.post("/providers/paid-dispatch", json={"model_id": "gpt-4o-mini", "tokens": 1000})
    assert denied.status_code == 200, denied.text
    assert denied.json()["denied"] is True
    assert denied.json()["paid_called"] is False
    assert denied.json()["started"] is False
    routed = client.post("/providers/route", json={"text": "Name one primary color."}).json()
    assert routed["model_id"] == "vayu-local-rules-v1"
    usage = client.get("/owner/usage").json()
    assert usage["request_count"] == 0
    assert usage["estimated_spend_usd"] == 0
    assert usage["budget"]["paid_fallback_authorized"] is False


def test_exec044_plan_stops_when_remaining_capacity_is_too_small(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _paid_ready(client)
    limited = client.patch(
        "/owner/budget",
        json={"daily_limit_usd": 0.0001, "hard_stop": True, "per_task_limit_usd": 0.50},
    )
    assert limited.status_code == 200, limited.text
    preview = client.post("/owner/spend/preview", json={"model_id": "gpt-4o-mini", "tokens": 1000}).json()
    assert preview["estimated_cost_usd"] > 0.0001
    assert preview["within_budget"] is False
    assert preview["started"] is False
    assert preview["paid_called"] is False


def test_exec045_unknown_price_requires_approval_before_reserve(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _paid_ready(client)
    client.app.state.vayu.providers.catalog["gpt-4o-mini"].est_cost_per_1k_tokens_usd = 0.0
    preview = client.post("/owner/spend/preview", json={"model_id": "gpt-4o-mini", "tokens": 1000}).json()
    assert preview["cost_known"] is False
    assert preview["estimated_cost_usd"] is None
    reserved = client.post("/owner/spend/reserve", json={"model_id": "gpt-4o-mini", "tokens": 1000}).json()
    assert reserved["reserved"] is False
    assert reserved["started"] is False
    assert reserved["paid_called"] is False


def test_exec046_second_settlement_does_not_double_count(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _paid_ready(client)
    reserved = client.post("/owner/spend/reserve", json={"model_id": "gpt-4o-mini", "tokens": 1000}).json()
    first = client.post(
        f"/owner/spend/reserve/{reserved['reservation_id']}/complete",
        json={"actual_tokens": 800, "input_tokens": 500, "output_tokens": 300},
    ).json()
    spend = client.get("/owner/usage").json()["estimated_spend_usd"]
    second = client.post(
        f"/owner/spend/reserve/{reserved['reservation_id']}/complete",
        json={"actual_tokens": 800, "input_tokens": 500, "output_tokens": 300},
    ).json()
    after = client.get("/owner/usage").json()
    assert first["reconciled"] is True
    assert second["duplicate_settlement"] is False
    assert after["estimated_spend_usd"] == spend
    assert after["usage_breakdown"]["input_tokens"] == 500


def test_exec047_concurrent_reservations_do_not_overspend(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _paid_ready(client)
    client.patch("/owner/budget", json={"daily_limit_usd": 0.0004, "hard_stop": True})
    router = client.app.state.vayu.providers

    def reserve():
        return router.reserve_spend(model_id="gpt-4o-mini", tokens=1000)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [future.result() for future in [pool.submit(reserve), pool.submit(reserve)]]
    reserved = [item for item in results if item.get("status") == "reserved"]
    refused = [item for item in results if item.get("reserved") is False]
    assert len(reserved) == 1
    assert len(refused) == 1
    assert router.usage_summary()["reserved_usd"] <= 0.0004


def test_exec048_free_candidate_is_selected_without_paid_fallback(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _paid_ready(client)
    routed = client.post("/providers/route", json={"text": "calculate 2 + 2"}).json()
    assert routed["model_id"] == "vayu-local-rules-v1"
    assert client.get("/owner/spend/fallback").json()["authorized"] is False
    assert client.get("/owner/usage").json()["request_count"] == 0
