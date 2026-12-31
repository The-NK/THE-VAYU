"""Research scope labels, access gates, relevance and retention metadata."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.research.retrieval import access_gate_reason

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "O" * 36


def test_research_scope_gates_relevance_and_retention(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    guide = (ROOT / "docs/parallel/secret-setup.md").read_text(encoding="utf-8")
    assert "do not keep a raw page body" in guide
    assert access_gate_reason("<html>Please complete the CAPTCHA to continue</html>")
    assert access_gate_reason("<html>Subscribe to continue reading this article</html>")
    assert access_gate_reason("<html><p>Public article about Python. The word captcha appears in a note.</p></html>") is None
    long_page = "<html><script>wgConfirmEditHCaptchaSiteKey</script><p>" + ("Public article. " * 200) + "</p></html>"
    assert access_gate_reason(long_page) is None

    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    client.patch("/permissions/browser.research", json={"granted": True})

    providers = client.get("/research/providers").json()
    wiki = next(item for item in providers["providers"] if item["id"] == "wikipedia")
    assert wiki["scope"] == "encyclopedia_only"
    assert wiki["general_web_search"] is False
    assert "NOT general web search" in wiki["notes"]
    assert providers["general_web_search_enabled"] is False
    assert "encyclopedia" in providers["limitation_notice"].lower()

    general = client.post(
        "/research/query",
        json={"query": "public topic", "require_general_search": True},
    ).json()
    assert general["status"] == "unavailable"
    assert general["general_web_search_used"] is False
    assert general.get("evidence") in (None, [])
    assert "hardcoded" not in str(general).lower()

    blocked = client.post(
        "/research/query",
        json={"query": "private article", "test_fixture": "blocked_403"},
    ).json()
    assert blocked["status"] == "blocked"
    assert blocked.get("evidence") in (None, [])
    assert "No fabricated content" in blocked["uncertainty_note"]

    captcha = client.post(
        "/research/query",
        json={"query": "gated article", "test_fixture": "blocked_captcha"},
    ).json()
    assert captcha["status"] == "blocked"
    assert captcha.get("evidence") in (None, [])
    assert "not bypassed" in captcha["uncertainty_note"]

    irrelevant = client.post(
        "/research/query",
        json={"query": "python latency budget", "test_fixture": "irrelevant"},
    ).json()
    note = (irrelevant.get("uncertainty_note") or "") + " " + str(irrelevant.get("answer") or "")
    assert "weak relevance" in note or irrelevant["status"] != "completed"
    assert "python latency" not in str(irrelevant.get("answer") or "").lower() or "pottery" in str(irrelevant)

    stored = client.get(f"/research/{irrelevant['research_id']}").json()
    blob = str(stored)
    assert "raw_body" not in stored
    assert "<html" not in blob
    assert stored["query"] == "python latency budget"
    assert "retrieved_at" in blob or stored.get("evidence") == []
