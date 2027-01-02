"""CE-048 opens an official documentation page instead of keeping the search snippet."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "P" * 36
DOCS = "https://docs.python.org/3/library/json.html"
FALSE_SNIPPET = "Snippet only: the json module does not exist."


class _DocsProvider:
    def search(self, query, *, limit, page, locale):
        del query, limit, page, locale
        return [
            {
                "title": "json — JSON encoder and decoder",
                "url": DOCS,
                "snippet": FALSE_SNIPPET,
                "published_at": "2026-12-01T00:00:00+00:00",
                "source_id": "src:docs",
                "trust_tier": "documentation",
            }
        ]


def test_ce048_official_docs_answer_uses_the_opened_page(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    app.state.vayu.research.live_provider = _DocsProvider()

    result = client.post(
        "/research/query",
        json={"query": "json dumps API documentation", "force_refresh": True},
    )
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["status"] == "completed", body.get("status")
    opened = next(item for item in body["evidence"] if item["url"] == DOCS)
    assert opened["retrieval_status"] == "opened"
    assert opened["method"] == "https_fetch"
    assert FALSE_SNIPPET not in opened["snippet"]
    answer = body["answer"]["text"]
    assert FALSE_SNIPPET not in answer
    assert "does not exist" not in answer
    assert "JSON" in answer or "json" in answer
    assert opened.get("locator")

    fetched = client.post("/research/fetch-url", json={"url": DOCS, "max_bytes": 2_000_000})
    assert fetched.status_code == 200, fetched.text
    page = fetched.json()
    assert page["retrieval_status"] == "retrieved"
    text = " ".join(
        [page.get("main_text") or ""]
        + [str(section.get("text") or "") for section in page.get("sections") or []]
    )
    assert "JSON" in text
    assert FALSE_SNIPPET not in text
    title = str(page.get("title") or opened.get("title") or "")
    if "documentation" in title.lower() and "Python" in title:
        version = title.split("Python", 1)[1].split("documentation", 1)[0].strip()
        assert version
        assert version in answer
    else:
        assert "did not state a version" in answer
