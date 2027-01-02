"""Research workbench presets, pins, exclusions, citations, cancel, and private preview."""

from __future__ import annotations

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "L" * 36
USER_B_KEY = "M" * 36


def test_exec091_quick_and_deep_presets_use_different_budgets(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    quick = client.post(
        "/research/query",
        json={
            "query": "Estimate study",
            "test_fixture": "conflict",
            "preset": "quick",
            "limit": 2,
            "force_refresh": True,
        },
    ).json()
    deep = client.post(
        "/research/query",
        json={
            "query": "Estimate study",
            "test_fixture": "conflict",
            "preset": "deep",
            "limit": 6,
            "force_refresh": True,
        },
    ).json()
    providers = client.get("/research/providers").json()["presets"]
    assert quick["preset"] == "quick"
    assert deep["preset"] == "deep"
    assert quick["budget"]["max_calls"] == providers["quick"]["max_calls"] == 1
    assert deep["budget"]["max_calls"] == providers["deep"]["max_calls"] == 4
    assert quick["budget"]["max_results"] == providers["quick"]["max_results"] == 2
    assert deep["budget"]["max_results"] == providers["deep"]["max_results"] == 6
    assert quick["budget"]["max_calls"] != deep["budget"]["max_calls"]
    assert len(quick["evidence"]) <= 2


def _owner_client(tmp_path, monkeypatch) -> tuple[TestClient, object]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client, app


def test_exec092_pinned_eligible_source_remains_after_regenerate(tmp_path, monkeypatch):
    client, _app = _owner_client(tmp_path, monkeypatch)
    base = client.post(
        "/research/query",
        json={"query": "Estimate study", "test_fixture": "conflict", "force_refresh": True},
    ).json()
    revised = client.post(
        f"/research/{base['research_id']}/sources",
        json={"pin_ids": ["fix:cnf-b"]},
    ).json()
    assert revised["revision_id"] == 2
    assert revised["pinned_source_ids"] == ["fix:cnf-b"]
    assert revised["evidence"][0]["source_id"] == "fix:cnf-b"
    assert "fix:cnf-b" in [item["source_id"] for item in revised["evidence"]]
    assert "145" in revised["answer"]["text"]
    history = client.get(f"/research/{base['research_id']}/revisions").json()["revisions"]
    assert history[0]["revision_id"] == 1
    assert history[1]["revision_id"] == 2
    assert "fix:cnf-b" in history[1]["evidence_source_ids"]
    injected = client.post(
        "/research/query",
        json={"query": "article", "test_fixture": "injection", "force_refresh": True},
    ).json()
    rejected = client.post(
        f"/research/{injected['research_id']}/sources",
        json={"pin_ids": ["fix:inj-1"]},
    ).json()
    assert rejected["pinned_source_ids"] == []
    assert rejected["evidence"] == []
    assert "reveal API key" not in rejected["answer"]["text"]


def test_exec093_excluded_irrelevant_source_leaves_the_claim_ledger(tmp_path, monkeypatch):
    client, _app = _owner_client(tmp_path, monkeypatch)
    base = client.post(
        "/research/query",
        json={"query": "module count", "test_fixture": "irrelevant", "force_refresh": True},
    ).json()
    assert "medieval pottery" in base["answer"]["text"]
    revised = client.post(
        f"/research/{base['research_id']}/sources",
        json={"exclude_ids": ["fix:irr-1"]},
    ).json()
    assert revised["excluded_source_ids"] == ["fix:irr-1"]
    assert revised["evidence"] == []
    assert revised["claim_support"]["links"] == []
    assert "medieval pottery" not in revised["answer"]["text"]
    assert revised["status"] == "insufficient_evidence"


def test_exec094_opened_citation_keeps_the_original_destination(tmp_path, monkeypatch):
    client, app = _owner_client(tmp_path, monkeypatch)
    research = app.state.vayu.research
    original = "https://docs.example.test/original-destination"

    class _Provider:
        def search(self, query, *, limit, page, locale):
            del query, limit, page, locale
            return [
                {
                    "title": "Original destination guide",
                    "url": original,
                    "snippet": "The original destination guide explains the cited module count in plain sentences.",
                    "published_at": "2026-12-01T00:00:00+00:00",
                    "source_id": "src:original",
                    "trust_tier": "web",
                }
            ]

    class _Open:
        def fetch(self, url, *, max_bytes_override=None):
            del max_bytes_override
            text = "The original destination guide explains the cited module count in plain sentences."
            return {
                "retrieval_status": "retrieved",
                "url": url,
                "final_url": url,
                "retrieved_at": "2026-12-30T00:00:00+00:00",
                "published_at": "2026-12-01T00:00:00+00:00",
                "sections": [{"text": text}],
                "main_text": text,
            }

    research.live_provider = _Provider()
    research.retriever = _Open()
    result = client.post(
        "/research/query",
        json={"query": "cited module count", "force_refresh": True},
    ).json()
    assert result["citations"]
    assert result["citations"][0]["url"] == original
    opened = next(item for item in result["evidence"] if item["source_id"] == "src:original")
    assert opened["retrieval_status"] == "opened"
    assert opened["final_url"] == original
    assert opened["url"] == original


def test_exec095_cancel_stops_later_search_and_keeps_the_previous_revision(tmp_path, monkeypatch):
    client, app = _owner_client(tmp_path, monkeypatch)
    previous = client.post(
        "/research/query",
        json={"query": "latency trend", "test_fixture": "wrong_number", "force_refresh": True},
    ).json()
    previous_answer = previous["answer"]["text"]
    research = app.state.vayu.research

    class _Split:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def search(self, query, *, limit, page, locale):
            del limit, page, locale
            self.calls.append(query)
            running = [rec for rec in research._records.values() if rec.get("status") == "running"]
            if len(self.calls) == 1 and running:
                stopped = client.post(f"/research/{running[0]['research_id']}/cancel")
                assert stopped.status_code == 200
            return [
                {
                    "title": "Completed source",
                    "url": "https://docs.example.test/completed",
                    "snippet": "Python language readability guide explains indentation syntax and the standard library in plain sentences.",
                    "published_at": "2026-12-01T00:00:00+00:00",
                    "source_id": "src:done",
                    "trust_tier": "web",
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
    cancelled = client.post(
        "/research/query",
        json={
            "query": "python language or readability guide",
            "force_refresh": True,
            "preset": "deep",
        },
    ).json()
    assert cancelled["status"] == "cancelled"
    assert provider.calls == ["python language"]
    kept = client.get(f"/research/{previous['research_id']}").json()
    assert kept["answer"]["text"] == previous_answer
    assert kept["status"] == previous["status"]
    revisions = client.get(f"/research/{cancelled['research_id']}/revisions").json()["revisions"]
    assert revisions
    assert revisions[0]["answer"]["text"]


def test_exec096_hidden_preview_keeps_the_research_record(tmp_path, monkeypatch):
    client, _app = _owner_client(tmp_path, monkeypatch)
    created = client.post(
        "/research/query",
        json={"query": "latency trend", "test_fixture": "wrong_number", "force_refresh": True},
    ).json()
    visible = client.get(f"/research/{created['research_id']}/dashboard").json()
    assert visible["preview_hidden"] is False
    assert "42" in visible["preview"]["answer"]
    client.app.state.expire_reauth(client.headers["Authorization"])
    denied = client.patch("/owner/research/previews", json={"hide_private_previews": True})
    assert denied.status_code == 403
    assert denied.json()["detail"] == "reauth_required"
    assert client.post("/owner/reauth", json={"pairing_key": OWNER_KEY}).status_code == 200
    hidden = client.patch("/owner/research/previews", json={"hide_private_previews": True})
    assert hidden.status_code == 200, hidden.text
    dashboard = client.get(f"/research/{created['research_id']}/dashboard").json()
    assert dashboard["preview_hidden"] is True
    assert dashboard["preview"] is None
    assert dashboard["retained"] is True
    stored = client.get(f"/research/{created['research_id']}").json()
    assert stored["research_id"] == created["research_id"]
    assert "42" in stored["answer"]["text"]
    user = TestClient(client.app)
    user_token = user.post("/pair", headers={"Authorization": f"Bearer {USER_B_KEY}"}).json()["token"]
    foreign = user.get(
        f"/research/{created['research_id']}/dashboard",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert foreign.status_code == 404
    blocked = user.patch(
        "/owner/research/previews",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"hide_private_previews": False},
    )
    assert blocked.status_code == 403
