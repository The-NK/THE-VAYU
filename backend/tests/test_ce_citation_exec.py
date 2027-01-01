"""Backend check that research claims stay inside the cited fixture excerpts."""

from __future__ import annotations

import re
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "8" * 36


def _make(tmp_path: Path, monkeypatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    return TestClient(create_app(cfg))


def _pair(client: TestClient) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce044_claim_table_stays_inside_fixture_excerpts(tmp_path, monkeypatch):
    client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    response = client.post(
        "/research/query",
        headers=owner,
        json={"query": "json api", "test_fixture": "docs_rank", "force_refresh": True},
    )
    assert response.status_code == 200, response.text
    result = response.json()
    evidence_urls = {item["url"] for item in result["evidence"] if item.get("url")}
    excerpts = {item["url"]: item.get("snippet") or "" for item in result["evidence"]}
    assert evidence_urls == {
        "https://docs.example.org/json",
        "https://blog.example.org/json-api",
    }
    support = result["claim_support"]
    assert support["snippet_only"] is True
    assert support["citation_count"] == 0
    for link in support["links"]:
        assert link["url"] in evidence_urls
        assert link["claim_basis"] == "context_only"
        assert excerpts[link["url"]]
    answer = result["answer"]["text"]
    assert "Official json API documentation for the current library." in excerpts[
        "https://docs.example.org/json"
    ]
    assert "page was not opened" in answer
    assert result["answer"]["definitive"] is False
    invented = [
        url
        for url in re.findall(r"https://[^\s]+", answer)
        if url.rstrip(".,)") not in evidence_urls
    ]
    assert invented == []
    stronger = client.post(
        "/research/query",
        headers=owner,
        json={
            "query": "Quarterly report",
            "test_fixture": "wrong_number",
            "proposed_answer": "Reported latency was 999 ms.",
            "force_refresh": True,
        },
    ).json()
    assert "999" in stronger["answer"]["claim_verification"]["unverified_numbers"]
    assert stronger["answer"]["definitive"] is False
    assert "999" not in stronger["answer"]["text"]
