"""Search breadth: official docs, dates, history, location, ambiguity, and empty results."""

from __future__ import annotations

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "L" * 36


def _client(tmp_path, monkeypatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def test_exec073_technical_query_ranks_official_docs_first(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "json API documentation", "test_fixture": "docs_rank", "force_refresh": True},
    ).json()
    assert result["query_plan"]["question_type"] == "technical"
    assert result["evidence"][0]["domain"] == "docs.example.org"
    assert result["evidence"][0]["trust_tier"] == "documentation"
    assert result["evidence"][1]["domain"] == "blog.example.org"


def test_exec074_publication_and_event_dates_stay_distinct(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "2024 announcement", "test_fixture": "dated_event", "force_refresh": True},
    ).json()
    row = result["freshness_ledger"][0]
    assert row["publication_date"].startswith("2025-01-10")
    assert row["event_date"] == "2024-11-02"
    assert row["publication_date"][:10] != row["event_date"]
    assert "2024" in (result.get("uncertainty_note") or "")


def test_exec075_historical_claim_shows_chronology_and_uncertainty(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={
            "query": "history of the printing press",
            "test_fixture": "historical",
            "force_refresh": True,
        },
    ).json()
    assert result["query_plan"]["question_type"] == "historical"
    note = result["uncertainty_note"] or ""
    assert "earlier to later" in note
    assert note.index("1890-01-01") < note.index("1998-01-01")
    assert "uncertain" in note
    assert result["answer"]["definitive"] is False


def test_exec076_missing_location_does_not_invent_a_city(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "public library hours", "force_refresh": True},
    ).json()
    assert result["status"] == "needs_clarification"
    assert result["evidence"] == []
    text = result["answer"]["text"]
    assert "location was not supplied" in text.lower()
    assert "Sacramento" not in text
    assert "Toronto" not in text
    supplied = client.post(
        "/research/query",
        json={"query": "library hours in canada", "test_fixture": "freshness_mix", "force_refresh": True},
    ).json()
    assert supplied["status"] != "needs_clarification"
    assert supplied["query_plan"]["jurisdiction"] == "canada"


def test_exec077_ambiguous_name_asks_which_entity(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "Mercury", "test_fixture": "ambiguous_name", "force_refresh": True},
    ).json()
    assert result["status"] == "needs_clarification"
    candidates = result["clarification"]["candidates"]
    assert "Mercury (planet)" in candidates
    assert "Mercury (element)" in candidates
    assert "Select one" in result["answer"]["text"]
    assert result["answer"]["text"].count("Mercury (planet)") == 1


def test_exec078_empty_search_revises_once_and_invents_nothing(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "zzzz no match subject", "test_fixture": "empty", "force_refresh": True},
    ).json()
    assert result["status"] == "insufficient_evidence"
    assert result["evidence"] == []
    assert result["citations"] == []
    executed = result["query_plan"]["executed_queries"]
    assert executed == ["zzzz no match subject", "zzzz no match"]
    assert "invent" not in (result["answer"]["text"] or "").lower()
