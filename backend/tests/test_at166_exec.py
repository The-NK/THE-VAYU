"""AT-166 answers a versioned Python API question from opened official documentation."""

from __future__ import annotations

import re

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.research.search import documentation_version, python_library_docs_url

OWNER_KEY = "Q" * 36
QUERY = "What does pathlib Path.read_text return in the Python API documentation"
DOCS = "https://docs.python.org/3/library/pathlib.html"
VERSION = re.compile(r"Python\s+(\d+\.\d+(?:\.\d+)?)")


def test_python_library_question_selects_official_docs():
    assert python_library_docs_url(QUERY) == DOCS
    assert python_library_docs_url("Python programming language") is None
    assert documentation_version("pathlib — Python 3.15.3 documentation") == "3.15.3"
    assert documentation_version("Untitled page") is None


def test_at166_versioned_api_answer_cites_opened_official_docs(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"

    result = client.post("/research/query", json={"query": QUERY, "force_refresh": True})
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["status"] == "completed", body
    assert body.get("general_web_search_used") is False
    assert body.get("source_mode") == "official_documentation"
    opened = next(item for item in body["evidence"] if item.get("retrieval_status") == "opened")
    assert opened["url"] == DOCS
    assert opened.get("method") == "https_fetch"
    assert opened.get("locator")
    answer = body["answer"]["text"]
    assert "read_text" in answer.lower() or "decoded contents" in answer.lower()
    assert "not opened" not in answer.lower()

    fetched = client.post("/research/fetch-url", json={"url": DOCS, "max_bytes": 2_000_000})
    assert fetched.status_code == 200, fetched.text
    page = fetched.json()
    assert page["retrieval_status"] == "retrieved"
    title = str(page.get("title") or "")
    stated = VERSION.search(title)
    if stated:
        assert stated.group(1) in answer
        assert opened.get("documentation_version") == stated.group(1)
    else:
        assert "did not state a version" in answer
    citations = body.get("citations") or []
    assert citations
    assert citations[0]["url"] == DOCS
    assert citations[0].get("locator") == opened.get("locator")
