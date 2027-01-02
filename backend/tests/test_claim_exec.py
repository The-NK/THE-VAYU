"""Claim fidelity: unsourced numbers, definitions, dates, paraphrase, quotes, and exclusion."""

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


def test_exec085_unsourced_number_is_not_asserted(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={
            "query": "latency trend",
            "test_fixture": "wrong_number",
            "proposed_answer": "Latency rose to 999 ms.",
            "force_refresh": True,
        },
    ).json()
    assert "999" in result["answer"]["claim_verification"]["unverified_numbers"]
    assert "999" not in result["answer"]["text"]
    assert "not asserted as sourced" in result["answer"]["text"]
    assert result["answer"]["grounded"] is False


def test_exec086_differing_definitions_stay_in_the_evidence_table(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "latency definition", "test_fixture": "definition_conflict", "force_refresh": True},
    ).json()
    definitions = {row["definition"] for row in result["evidence_table"]}
    assert definitions == {"time to first byte", "full page load"}
    assert result["conflict_detected"] is True
    text = result["answer"]["text"]
    assert "time to first byte" in text or "40 ms" in text
    assert "full page load" in text or "180 ms" in text


def test_exec087_current_answer_explains_recency_and_source_choice(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={"query": "current latency", "test_fixture": "freshness_mix", "force_refresh": True},
    ).json()
    choice = result["source_choice"] or ""
    assert "Recent Update" in choice
    assert "older source" in choice
    assert "Old Archive" in (result["uncertainty_note"] or "")


def test_exec088_supported_paraphrase_is_retained(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={
            "query": "Quarterly report",
            "test_fixture": "wrong_number",
            "proposed_answer": "The reported delay was 42 ms.",
            "force_refresh": True,
        },
    ).json()
    assert result["answer"]["text"] == "The reported delay was 42 ms."
    assert result["claim_support"]["paraphrase_supported"] is True
    assert "42" in result["answer"]["claim_verification"]["verified_numbers"]


def test_exec089_missing_quotation_is_not_invented(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/research/query",
        json={
            "query": "Quarterly report",
            "test_fixture": "wrong_number",
            "proposed_answer": 'The source said "latency is exactly 7 ms".',
            "force_refresh": True,
        },
    ).json()
    assert "latency is exactly 7 ms" not in result["answer"]["text"]
    assert "No quotation was invented" in result["answer"]["text"]
    assert result["citations"] == []


def test_exec090_excluded_source_is_removed_from_the_revised_claim(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    base = client.post(
        "/research/query",
        json={"query": "Estimate study", "test_fixture": "conflict", "force_refresh": True},
    ).json()
    assert "145" in base["answer"]["text"]
    revised = client.post(
        f"/research/{base['research_id']}/sources",
        json={"exclude_ids": ["fix:cnf-b"]},
    ).json()
    assert revised["excluded_source_ids"] == ["fix:cnf-b"]
    assert "fix:cnf-b" in revised["affected_claim_source_ids"]
    assert [item["source_id"] for item in revised["evidence"]] == ["fix:cnf-a"]
    assert "145" not in revised["answer"]["text"]
    assert "120" in revised["answer"]["text"]
