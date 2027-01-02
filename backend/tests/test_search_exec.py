"""Offline search availability, credential failure, preference, quota, and URL retrieval."""

from __future__ import annotations

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "L" * 36
BAD_KEY = "tvly-invalid-search-0001"
TAVILY_KEY = "tvly-fixture-aaaa1111"
BRAVE_KEY = "brave-fixture-bbbb2222"


def _app(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return app, client


def test_exec067_missing_search_keys_leave_general_search_unavailable(tmp_path, monkeypatch):
    _app_obj, client = _app(tmp_path, monkeypatch)
    providers = client.get("/research/providers").json()
    assert providers["general_web_search_enabled"] is False
    assert providers["active_scope"] == "encyclopedia_and_direct_url_only"
    assert "not configured" in providers["limitation_notice"].lower()
    query = client.post(
        "/research/query",
        json={"query": "current topic", "require_general_search": True, "force_refresh": True},
    ).json()
    assert query["status"] == "unavailable"
    assert query["general_web_search_used"] is False
    assert "TAVILY_API_KEY" in query["uncertainty_note"]


def test_exec069_invalid_search_credential_hides_the_raw_key(tmp_path, monkeypatch):
    _app_obj, client = _app(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        json={"provider": "tavily", "label": "bad", "secret_value": BAD_KEY},
    )
    assert added.status_code == 200, added.text
    assert BAD_KEY not in added.text
    credential_id = added.json()["credential_id"]
    checked = client.post(
        f"/owner/credentials/{credential_id}/test",
        json={"simulated_status": 401},
    )
    assert checked.status_code == 200, checked.text
    body = checked.json()
    assert body["status"] == "invalid_credentials"
    assert body["ok"] is False
    assert BAD_KEY not in checked.text
    listed = client.get("/owner/credentials")
    assert BAD_KEY not in listed.text
    assert listed.json()["items"][0]["status"] == "disabled"


def test_exec070_preferred_search_provider_is_honored_and_fallback_is_explicit(tmp_path, monkeypatch):
    app, client = _app(tmp_path, monkeypatch)
    assert (
        client.post(
            "/owner/credentials",
            json={"provider": "tavily", "label": "t", "secret_value": TAVILY_KEY},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/owner/credentials",
            json={"provider": "brave", "label": "b", "secret_value": BRAVE_KEY},
        ).status_code
        == 200
    )
    calls = {"tavily": 0, "brave": 0}

    class _Tavily:
        def search(self, req, *, api_key):
            del req
            assert api_key == TAVILY_KEY
            calls["tavily"] += 1
            return [
                {
                    "title": "Tavily source",
                    "url": "https://tavily-result.example.org/article",
                    "domain": "tavily-result.example.org",
                    "snippet": "Indexed tavily result.",
                    "published_at": "2026-12-01T00:00:00+00:00",
                    "source_id": "tavily:1",
                    "trust_tier": "general_web",
                }
            ]

    class _Brave:
        def search(self, req, *, api_key):
            del req
            assert api_key == BRAVE_KEY
            calls["brave"] += 1
            return [
                {
                    "title": "Brave source",
                    "url": "https://brave-result.example.org/article",
                    "domain": "brave-result.example.org",
                    "snippet": "Indexed brave result.",
                    "published_at": "2026-12-02T00:00:00+00:00",
                    "source_id": "brave:1",
                    "trust_tier": "general_web",
                }
            ]

    class _FailTavily:
        def search(self, req, *, api_key):
            del req, api_key
            calls["tavily"] += 1
            raise RuntimeError("tavily_http_503")

    research = app.state.vayu.research
    research._tavily_adapter = _Tavily()
    research._brave_adapter = _Brave()
    chosen = client.post(
        "/research/query",
        json={
            "query": "latency study",
            "preferred_provider": "brave",
            "require_general_search": True,
            "force_refresh": True,
        },
    ).json()
    assert chosen["preferred_provider"] == "brave"
    assert chosen["provider_used"] == "brave"
    assert chosen["provider_selection"] == "brave"
    assert chosen["fallback_used"] is False
    assert calls["brave"] == 1
    assert calls["tavily"] == 0
    assert TAVILY_KEY not in str(chosen) and BRAVE_KEY not in str(chosen)

    research._tavily_adapter = _FailTavily()
    fallback = client.post(
        "/research/query",
        json={
            "query": "latency study fallback",
            "preferred_provider": "tavily",
            "require_general_search": True,
            "force_refresh": True,
        },
    ).json()
    assert fallback["preferred_provider"] == "tavily"
    assert fallback["provider_used"] == "brave"
    assert fallback["fallback_used"] is True
    assert str(fallback["fallback_reason"]).startswith("primary_failed:tavily:")
    assert calls["tavily"] == 1
    assert calls["brave"] == 2


def test_exec071_search_quota_returns_a_retry_window_and_stops_polling(tmp_path, monkeypatch):
    app, client = _app(tmp_path, monkeypatch)
    assert (
        client.post(
            "/owner/credentials",
            json={"provider": "tavily", "label": "rate", "secret_value": TAVILY_KEY},
        ).status_code
        == 200
    )
    calls = {"n": 0}

    class _Limited:
        def search(self, req, *, api_key):
            del req, api_key
            calls["n"] += 1
            raise RuntimeError("tavily_http_429")

    app.state.vayu.research._tavily_adapter = _Limited()
    first = client.post(
        "/research/query",
        json={"query": "latency study", "require_general_search": True, "force_refresh": True},
    ).json()
    second = client.post(
        "/research/query",
        json={"query": "latency study again", "require_general_search": True, "force_refresh": True},
    ).json()
    assert first["status"] == "rate_limited"
    assert first["retry_after_seconds"] == 60
    assert second["status"] == "rate_limited"
    assert second["calls_suppressed"] is True
    assert second["retry_after_seconds"] >= 1
    assert calls["n"] == 1

    fixture = client.post(
        "/research/query",
        json={"query": "fixture quota", "test_fixture": "quota_429", "force_refresh": True},
    ).json()
    assert fixture["status"] == "blocked"
    assert "429" in fixture["uncertainty_note"]
    assert fixture["retry_after_seconds"] >= 1


def test_exec072_public_url_retrieval_does_not_enable_search(tmp_path, monkeypatch):
    _app_obj, client = _app(tmp_path, monkeypatch)
    before = client.get("/research/providers").json()
    assert before["general_web_search_enabled"] is False
    fetched = client.post(
        "/research/fetch-url",
        json={"url": "https://docs.python.org/3/library/json.html"},
    )
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["retrieval_status"] == "retrieved"
    after = client.get("/research/providers").json()
    assert after["general_web_search_enabled"] is False
    assert after["active_scope"] == "encyclopedia_and_direct_url_only"
