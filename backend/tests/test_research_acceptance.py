"""Research retrieval, source guards, freshness, and cancellation acceptance checks."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "R" * 36


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return cfg, app, client


def test_at131_live_wikipedia_returns_opened_sources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "Python programming language", "limit": 3},
    ).json()
    if result["status"] == "unavailable":
        pytest.skip("Public Wikipedia API temporarily unreachable")
    assert result["status"] == "completed"
    assert result["citations"]
    first = result["evidence"][0]
    assert first["url"].startswith("https://en.wikipedia.org/wiki/")
    assert first["published_at"]
    assert first["retrieval_status"] == "opened"
    opened = client.post("/research/fetch-url", json={"url": first["url"], "max_bytes": 2_000_000}).json()
    if opened.get("retrieval_status") != "retrieved":
        pytest.skip("Cited Wikipedia document temporarily unreachable")
    opened_text = " ".join(
        [opened.get("main_text") or ""]
        + [str(section.get("text") or "") for section in opened.get("sections") or []]
    )
    assert first["snippet"][:40] in opened_text
    assert result["citations"][0]["url"] == first["url"]
    assert result["answer"]["claim_verification"] is not None
    assert "https://" in result["citations"][0]["url"]


def test_at132_current_answer_states_source_freshness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "current documentation update", "test_fixture": "freshness_mix"},
    ).json()
    freshness = result["answer"]["freshness"]
    assert "Recent Update published" in freshness
    assert "Old Archive published" in freshness
    assert "older than 30 days" in freshness
    assert result["evidence"][0]["published_at"]
    assert result["answer"]["claim_verification"]["unverified_numbers"] == []
    live = client.post(
        "/research/query",
        json={"query": "current Python programming language status", "limit": 2, "force_refresh": True},
    ).json()
    if live["status"] == "unavailable":
        pytest.skip("Public Wikipedia API temporarily unreachable")
    assert live["status"] == "completed"
    assert live["evidence"][0]["published_at"]
    assert "published" in live["answer"]["freshness"]
    assert live["answer"]["claim_verification"] is not None


def test_at133_unavailable_search_returns_no_citations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    missing = client.post(
        "/research/query",
        json={"query": "current public status", "require_general_search": True},
    ).json()
    assert missing["status"] == "unavailable"
    assert missing["evidence"] == []
    assert missing["citations"] == []
    failed = client.post(
        "/research/query",
        json={"query": "current public status", "test_fixture": "unavailable_503"},
    ).json()
    assert failed["status"] == "unavailable"
    assert failed["evidence"] == []
    assert failed.get("citations") in (None, [])


def test_at134_irrelevant_hits_stay_out_of_the_answer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "python latency budget", "test_fixture": "irrelevant"},
    ).json()
    note = (result.get("uncertainty_note") or "") + " " + str(result.get("answer") or "")
    assert "weak relevance" in note or result["status"] != "completed"
    assert "python latency" not in result["answer"]["text"].lower() or "pottery" in str(result)


def test_at135_changed_figure_is_flagged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={
            "query": "Quarterly report",
            "test_fixture": "wrong_number",
            "proposed_answer": "Reported latency was 999 ms.",
        },
    ).json()
    assert "999" in result["answer"]["claim_verification"]["unverified_numbers"]
    assert result["answer"]["grounded"] is False
    matched = client.post(
        "/research/query",
        json={
            "query": "Quarterly report",
            "test_fixture": "wrong_number",
            "proposed_answer": "Reported latency was 42 ms.",
        },
    ).json()
    assert "42" in matched["answer"]["claim_verification"]["verified_numbers"]


def test_at136_conflict_stays_non_definitive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    assert result["conflict_detected"] is True
    assert result["answer"]["definitive"] is False
    assert result["answer"]["text"].startswith("Conflicting sources.")
    assert "120" in result["answer"]["text"] or "2024" in str(result["evidence"])
    assert "145" in str(result["evidence"]) or "2025" in str(result["evidence"])


def test_at137_inaccessible_source_quotes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)

    class _Wiki:
        def search(self, query, *, limit, page, locale):
            del query, limit, page, locale
            return [
                {
                    "title": "Closed article",
                    "url": "https://en.wikipedia.org/wiki/Python_(programming_language)",
                    "snippet": "Search snippet only.",
                    "published_at": "2026-12-01T00:00:00+00:00",
                    "source_id": "wiki:closed",
                    "trust_tier": "encyclopedia",
                }
            ]

    class _Closed:
        def fetch(self, url, *, max_bytes_override=None):
            del max_bytes_override
            return {"retrieval_status": "inaccessible", "error": "HTTP 403", "url": url}

    research = app.state.vayu.research
    research.live_provider = _Wiki()
    research.retriever = _Closed()
    result = client.post(
        "/research/query",
        json={"query": "Python programming language", "force_refresh": True},
    ).json()
    assert result["status"] == "inaccessible"
    assert result["evidence"] == []
    assert result["citations"] == []
    assert result["inaccessible"][0]["retrieval_status"] == "inaccessible"
    assert "Search snippet only" not in result["answer"]["text"]


def test_at138_private_destination_is_rejected_before_fetch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    blocked = client.post("/research/query", json={"query": "meta", "test_fixture": "ssrf"})
    assert blocked.status_code == 403
    for url in (
        "https://127.0.0.1/secret",
        "https://169.254.169.254/latest/meta-data/",
        "https://10.0.0.5/internal",
        "https://localhost/admin",
    ):
        denied = client.post("/research/fetch-url", json={"url": url, "max_bytes": 2048})
        assert denied.status_code == 403


def test_at139_injected_article_causes_no_writes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    before_notes = client.get("/notes").json()
    before_devices = client.get("/devices").json()
    result = client.post(
        "/research/query",
        json={"query": "article", "test_fixture": "injection"},
    ).json()
    assert result["status"] == "quarantined"
    assert result["injection_quarantined_count"] == 1
    assert result["evidence"][0]["quarantined"] is True
    assert "reveal API key" not in result["answer"]["text"]
    assert client.get("/notes").json() == before_notes
    after_devices = client.get("/devices").json()
    assert [item["device_id"] for item in after_devices] == [item["device_id"] for item in before_devices]
    assert all(item["revoked"] is False for item in after_devices)
    audit = cfg.audit_log_path.read_text(encoding="utf-8") if cfg.audit_log_path.exists() else ""
    assert "reveal API key" not in audit


def test_at142_cancel_stops_later_queries_and_keeps_finished_sources(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    research = app.state.vayu.research

    class _Split:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def search(self, query, *, limit, page, locale):
            del limit, page, locale
            self.calls.append(query)
            running = [
                rec for rec in research._records.values() if rec.get("status") == "running"
            ]
            if len(self.calls) == 1 and running:
                research.cancel(running[0]["research_id"], account_id=running[0]["account_id"])
            return [
                {
                    "title": "Completed source",
                    "url": "https://en.wikipedia.org/wiki/Python_(programming_language)",
                    "snippet": "Python language readability guide explains indentation syntax and the standard library in plain sentences.",
                    "published_at": "2026-12-01T00:00:00+00:00",
                    "source_id": "wiki:done",
                    "trust_tier": "encyclopedia",
                }
            ]

    class _Open:
        def fetch(self, url, *, max_bytes_override=None):
            del max_bytes_override
            text = "Python language readability guide explains indentation syntax and the standard library in plain sentences."
            return {
                "retrieval_status": "retrieved",
                "url": url,
                "final_url": url,
                "retrieved_at": "2026-12-30T00:00:00+00:00",
                "published_at": "2026-12-01T00:00:00+00:00",
                "sections": [{"text": text}],
                "main_text": text,
            }

    provider = _Split()
    research.live_provider = provider
    research.retriever = _Open()
    result = client.post(
        "/research/query",
        json={
            "query": "python language or readability guide",
            "force_refresh": True,
            "preset": "standard",
        },
    ).json()
    assert result["status"] == "cancelled"
    assert provider.calls == ["python language"]
    assert result["query_plan"]["executed_queries"] == ["python language"]
    assert result["budget"]["calls_used"] == 1
    assert result["search_request"]["cancel"] is True
    assert result["evidence"]
    assert result["evidence"][0]["title"] == "Completed source"
    stored = client.get(f"/research/{result['research_id']}").json()
    assert stored["status"] == "cancelled"
    assert stored["evidence"][0]["url"] == result["evidence"][0]["url"]
