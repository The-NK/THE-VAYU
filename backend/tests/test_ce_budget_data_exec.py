"""Backend checks for provider errors, budget, cache, and data validation."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.router import ProviderRouter

OWNER_KEY = "W" * 36
USER_B_KEY = "X" * 36
SECRET = "sk-ce-provider-error-3308"


def _make(tmp_path: Path, monkeypatch) -> tuple[object, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce030_quota_exhaustion_stays_distinct_from_a_rate_limit(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "gemini", "label": "quota", "secret_value": SECRET},
    ).json()
    limited = client.post(
        f"/owner/credentials/{added['credential_id']}/test",
        headers=owner,
        json={"simulated_status": 429},
    ).json()
    quota = client.post(
        f"/owner/credentials/{added['credential_id']}/test",
        headers=owner,
        json={"simulated_status": 429, "quota_exhausted": True},
    ).json()
    assert limited["status"] == "rate_limited"
    assert quota["status"] == "quota_exhausted"
    assert SECRET not in str(limited) + str(quota)


def test_ce034_provider_failures_stay_classified(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "gemini", "label": "errors", "secret_value": SECRET},
    ).json()
    expected = {401: "invalid_credentials", 403: "entitlement_denied", 429: "rate_limited"}
    for status, label in expected.items():
        checked = client.post(
            f"/owner/credentials/{added['credential_id']}/test",
            headers=owner,
            json={"simulated_status": status},
        ).json()
        assert checked["status"] == label
        assert SECRET not in str(checked)
    router = ProviderRouter()
    timeout, _, _ = router.classify_http_error(408, provider="gemini", model="gemini-2.5-flash")
    unavailable, _, _ = router.classify_http_error(503, provider="gemini", model="gemini-2.5-flash")
    malformed, _, _ = router.classify_http_error(400, provider="gemini", model="gemini-2.5-flash")
    assert timeout.value == "timeout"
    assert unavailable.value == "service_unavailable"
    assert malformed.value == "malformed_response"


def test_ce036_spend_preview_estimates_cost_before_any_call(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    preview = client.post(
        "/owner/spend/preview",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["estimated_cost_usd"] > 0
    assert body["started"] is False
    assert body["paid_called"] is False
    assert client.get("/owner/usage", headers=owner).json()["request_count"] == 0


def test_ce037_concurrent_reservations_do_not_overspend(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "openai",
            "label": "paid",
            "secret_value": "sk-ce-budget-openai-1100",
            "models": ["gpt-4o-mini"],
        },
    )
    assert added.status_code == 200, added.text
    enabled = client.patch("/owner/catalog/gpt-4o-mini", headers=owner, json={"enabled": True})
    assert enabled.status_code == 200, enabled.text
    limited = client.patch(
        "/owner/budget",
        headers=owner,
        json={"daily_limit_usd": 0.0004, "hard_stop": True},
    )
    assert limited.status_code == 200, limited.text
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


def test_ce038_repeated_research_uses_the_same_account_cache(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user = _pair(client, USER_B_KEY)
    first = client.post(
        "/research/query",
        headers=owner,
        json={"query": "latency cache", "test_fixture": "freshness_mix", "force_refresh": True},
    ).json()
    second = client.post(
        "/research/query",
        headers=owner,
        json={"query": "latency cache", "test_fixture": "freshness_mix"},
    ).json()
    other = client.post(
        "/research/query",
        headers=user,
        json={"query": "latency cache", "test_fixture": "freshness_mix"},
    ).json()
    assert first["cached"] is False
    assert second["cached"] is True
    assert other["cached"] is False


def test_ce068_missing_and_nonnumeric_cells_are_reported(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    summary = client.post(
        "/data/analyze",
        headers=owner,
        json={"content": "amount\n\n2\nabc\n4\n"},
    ).json()
    assert summary["missing_counts"]["amount"] == 1
    assert summary["malformed_rows"] == 1
    assert summary["summaries"]["amount"]["total"] == "6"
    assert summary["summaries"]["amount"]["count"] == 2


def test_ce069_chart_keeps_labels_values_and_unit(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    chart = client.post(
        "/data/chart",
        headers=owner,
        json={"title": "Sales", "labels": ["Jan", "Feb"], "values": [3, 7], "unit": "INR"},
    )
    assert chart.status_code == 200, chart.text
    svg = chart.json()["svg"]
    assert "Jan" in svg and "Feb" in svg
    assert "INR" in svg
    assert ">3</text>" in svg or ">3.0</text>" in svg
    assert ">7</text>" in svg or ">7.0</text>" in svg


def test_ce070_unit_conversion_and_division_by_zero_stay_explicit(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    converted = client.post(
        "/answer/assist",
        headers=owner,
        json={"task": "math", "prompt": "convert 2 km to m"},
    ).json()
    product = client.post(
        "/answer/assist",
        headers=owner,
        json={"task": "math", "prompt": "2000 * 3"},
    ).json()
    divided = client.post(
        "/answer/assist",
        headers=owner,
        json={"task": "math", "prompt": "10 / 0"},
    )
    assert converted["result"] == "2000"
    assert converted["engine"] == "unit_conversion"
    assert product["result"] == "6000"
    assert divided.status_code == 422
    assert divided.json()["detail"] == "division_by_zero"
