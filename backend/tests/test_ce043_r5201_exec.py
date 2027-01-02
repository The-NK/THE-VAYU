"""Source opening with redirect checks, and the maintained handoff record."""

from __future__ import annotations

import re
import socket
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "X" * 36
ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://docs.example.test/selected-page"
QUERY = "Python programming language"


def _public_addr(host, port, *args, **kwargs):
    del host, args, kwargs
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", port or 443))]


def test_ce043_selected_page_opens_and_a_private_redirect_is_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"

    result = client.post(
        "/research/query",
        json={"query": QUERY, "limit": 3, "force_refresh": True},
    )
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["status"] == "completed", body.get("status")
    selected = next(item for item in body["evidence"] if item.get("retrieval_status") == "opened")
    assert selected["url"].startswith("https://")
    assert selected.get("method") == "https_fetch"
    assert "not opened" not in body["answer"]["text"]

    opened = client.post(
        "/research/fetch-url",
        json={"url": selected["url"], "max_bytes": 2_000_000},
    )
    assert opened.status_code == 200, opened.text
    fetched = opened.json()
    assert fetched["retrieval_status"] == "retrieved"
    assert str(fetched.get("final_url") or fetched.get("url") or "").startswith("https://")

    monkeypatch.setattr(socket, "getaddrinfo", _public_addr)

    def build(handler):
        class _Opener:
            def open(self, req, timeout=None):
                del timeout
                handler.redirect_request(req, None, 302, "Found", {}, "https://127.0.0.1/secret")
                raise AssertionError("private hop opened")

        return _Opener()

    monkeypatch.setattr("vayu_engine.research.retrieval.urllib.request.build_opener", build)
    denied = client.post("/research/fetch-url", json={"url": SOURCE})
    assert denied.status_code == 403
    detail = denied.json()["detail"]
    assert "127.0.0.1" in detail or "non-public" in detail


def test_wikipedia_search_retries_one_transient_error(monkeypatch):
    calls = {"n": 0}

    class Reply:
        status = 200

        def __init__(self, body: bytes):
            self._body = body

        def read(self, _n):
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class Opener:
        def open(self, req, timeout=None):
            del req, timeout
            calls["n"] += 1
            if calls["n"] == 1:
                return Reply(b'{"error":{"code":"internal_api_error_MWException","info":"temporary"}}')
            return Reply(
                b'{"query":{"search":[{"title":"Python (programming language)","pageid":1,'
                b'"snippet":"Python is a programming language.","timestamp":"2026-12-18T00:00:00Z"}]}}'
            )

    monkeypatch.setattr(
        "vayu_engine.research.search.urllib.request.build_opener",
        lambda *_args, **_kwargs: Opener(),
    )
    from vayu_engine.research.search import WikipediaLiveSearchProvider

    hits = WikipediaLiveSearchProvider().search("Python programming language", limit=3)
    assert calls["n"] == 2
    assert hits[0]["url"].startswith("https://en.wikipedia.org/wiki/")


def test_r5201_handoff_names_branch_commit_gates_and_blockers():
    text = (ROOT / "HANDOFF.md").read_text(encoding="utf-8")
    assert "cursor/intelligence-backend-3fc5" in text
    assert re.search(r"tested source `[0-9a-f]{40}`", text)
    assert "NOT READY" in text
    assert "BLOCKED:" in text
    assert "pytest" in text
    assert "CE-139" in text and "stay open" in text
