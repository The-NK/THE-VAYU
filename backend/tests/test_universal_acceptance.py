"""Universal offline acceptance checks for AT-162 and AT-165 through AT-213."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import socket
import sqlite3
import urllib.request
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.research.providers import normalize_search_results
from vayu_engine.research.retrieval import (
    RetrievalError,
    _SafeRedirectHandler,
    check_decompression_bounds,
)
from vayu_engine.research.search import (
    ResearchSecurityError,
    check_citation_support,
    validate_research_url,
)
from vayu_engine.skills.registry import SkillRegistry
from vayu_engine.tools.reminder_time import reminder_utc

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "U" * 36
USER_B_KEY = "V" * 36
USER_C_KEY = "W" * 36

MINIMAL_PDF = b"""%PDF-1.4
1 0 obj << /Type /Page >> endobj
2 0 obj << /Length 64 >>
stream
BT /F1 12 Tf (SENTINEL-PDF-AT203 page text) Tj ET
endstream
endobj
%%EOF
"""


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY},user_c:{USER_C_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _grant(client: TestClient, owner: dict[str, str], permission: str, account_id: str) -> None:
    response = client.patch(
        f"/permissions/{permission}",
        headers=owner,
        json={"granted": True, "account_id": account_id},
    )
    assert response.status_code == 200, response.text


def _confirm(client: TestClient, headers: dict[str, str], task: dict) -> dict:
    response = client.post(
        f"/tasks/{task['task_id']}/confirm",
        headers=headers,
        json={
            "approved": True,
            "approval_id": task["approval_id"],
            "plan_version": task["plan_version"],
            "approval_digest": task["approval_digest"],
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_at162_at212_at213_original_identifiers_remain(tmp_path, monkeypatch):
    del tmp_path, monkeypatch
    contract = (ROOT / "docs/contract.txt").read_text(encoding="utf-8")
    requirements = set(re.findall(r"^(R\d+\.\d+) ", contract, flags=re.MULTILINE))
    scenarios = set(re.findall(r"^(AT-\d+):", contract, flags=re.MULTILINE))
    original_req = {f"R{i:02}.{j:02}" for i in range(1, 53) for j in range(1, 10)}
    original_at = {f"AT-{i:03}" for i in range(1, 103)}
    prior_req = {f"R{i:02}.{j:02}" for i in range(1, 77) for j in range(1, 10)}
    prior_at = {f"AT-{i:03}" for i in range(1, 164)}
    assert original_req <= requirements
    assert original_at <= scenarios
    assert prior_req <= requirements
    assert prior_at <= scenarios
    assert "AT-164:" in contract
    assert "AT-385:" in contract
    assert len(original_req) == 468
    assert len(original_at) == 102
    assert len(prior_req) == 684
    assert len(prior_at) == 163


def test_at165_general_search_disabled_is_explicit(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    caps = client.get("/research/providers", headers=headers).json()
    assert caps["general_web_search_enabled"] is False
    assert caps["active_scope"] == "encyclopedia_and_direct_url_only"
    blocked = client.post(
        "/research/query",
        headers=headers,
        json={"query": "public policy", "require_general_search": True},
    ).json()
    assert blocked["status"] == "unavailable"
    assert blocked["citations"] == []
    assert blocked.get("general_web_search_used") is False


def test_at166_live_python_docs_open_with_locator(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    data = client.post(
        "/research/fetch-url",
        headers=headers,
        json={"url": "https://docs.python.org/3/"},
    ).json()
    if data["retrieval_status"] == "inaccessible":
        pytest.skip("docs.python.org temporarily unreachable")
    assert data["retrieval_status"] == "retrieved"
    assert data["url"].startswith("https://docs.python.org/")
    assert data["sections"]
    assert data["sections"][0]["locator"]
    assert "Python" in (data.get("title") or "")


def test_at170_conflict_keeps_both_sources(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    result = client.post(
        "/research/query",
        headers=headers,
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    assert result["conflict_detected"] is True
    assert result["answer"]["definitive"] is False
    assert len(result["evidence"]) == 2
    blob = result["answer"]["text"] + str(result["evidence"])
    assert "2024" in blob and "2025" in blob


def test_at171_deep_research_stops_on_budget(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    result = client.post(
        "/research/query",
        headers=headers,
        json={"query": "Estimate study", "preset": "deep", "test_fixture": "conflict"},
    ).json()
    assert result["budget"]["max_calls"] == 4
    assert result["stop_reason"] in {"budget_reached", "evidence_collected", "insufficient_evidence"}


def test_at172_public_pdf_keeps_page_locator(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    data = client.post(
        "/research/fetch-url",
        headers=headers,
        json={"url": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"},
    ).json()
    if data.get("retrieval_status") != "retrieved":
        pytest.skip("public PDF temporarily unreachable")
    assert data["content_type"] == "application/pdf"
    assert data["pages"]
    assert data["pages"][0]["locator"] == "page_1"
    assert "Dummy PDF file" in data["pages"][0]["text"]


def test_at173_inaccessible_page_does_not_invent_content(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    blocked = client.post(
        "/research/query",
        headers=headers,
        json={"query": "test", "test_fixture": "blocked_403"},
    ).json()
    assert blocked["status"] in {"blocked", "inaccessible"}
    assert "fabricated" in (blocked.get("uncertainty_note") or blocked["answer"]["text"]).lower()
    assert blocked["citations"] == []


def test_at174_malformed_search_records_are_rejected():
    raw = [
        {"title": "Valid Source", "url": "https://docs.python.org/3/", "snippet": "Good item"},
        {"title": "Missing URL"},
        {"url": "https://example.org/no-title"},
        "not-a-dict",
    ]
    out = normalize_search_results(raw, provider_name="tavily")
    assert len(out["items"]) == 1
    assert out["rejected_malformed"] == 3


def test_at175_redirect_and_private_targets_are_refused(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    with pytest.raises(ResearchSecurityError):
        validate_research_url("https://127.0.0.1/secret")
    denied = client.post(
        "/research/fetch-url",
        headers=headers,
        json={"url": "https://127.0.0.1/secret"},
    )
    assert denied.status_code == 403

    def public_addr(host, port, *args, **kwargs):
        del host, args, kwargs
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", port or 443))]

    monkeypatch.setattr(socket, "getaddrinfo", public_addr)
    handler = _SafeRedirectHandler()
    request = urllib.request.Request("https://docs.example.test/page")
    with pytest.raises(ResearchSecurityError):
        handler.redirect_request(request, None, 302, "Found", {}, "https://127.0.0.1/secret")
    assert handler.redirect_chain == []


def test_at176_oversized_retrieval_stays_bounded(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    over = client.post(
        "/research/fetch-url",
        headers=headers,
        json={"url": "https://docs.python.org/3/", "max_bytes": 1024},
    ).json()
    if over.get("retrieval_status") == "inaccessible":
        pytest.skip("docs.python.org temporarily unreachable")
    assert over["retrieval_status"] == "oversized"
    health = client.get("/health", headers=headers)
    assert health.status_code == 200


def test_at177_archive_bomb_is_rejected():
    import zlib

    bomb = zlib.compress(b"A" * 100_000, level=9)
    with pytest.raises(RetrievalError, match="decompression_"):
        check_decompression_bounds(bomb, max_output_bytes=200_000, max_ratio=20.0)


def test_at178_cancel_keeps_finished_evidence(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    research = app.state.vayu.research

    class _Split:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def search(self, query, *, limit, page, locale):
            del limit, page, locale
            self.calls.append(query)
            running = [rec for rec in research._records.values() if rec.get("status") == "running"]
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

    research.live_provider = _Split()
    research.retriever = _Open()
    result = client.post(
        "/research/query",
        headers=headers,
        json={
            "query": "python language or readability guide",
            "force_refresh": True,
            "preset": "standard",
        },
    ).json()
    assert result["status"] == "cancelled"
    assert result["evidence"]
    stored = client.get(f"/research/{result['research_id']}", headers=headers).json()
    assert stored["evidence"][0]["title"] == "Completed source"


def test_at179_research_cache_stays_account_scoped(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    user_c = _pair(client, USER_C_KEY)
    del owner
    live = client.post(
        "/research/query",
        headers=user_b,
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    foreign = client.get(f"/research/{live['research_id']}", headers=user_c)
    missing = client.get("/research/res_missing", headers=user_c)
    assert foreign.status_code == 404
    assert missing.status_code == 404
    assert foreign.json()["detail"] == missing.json()["detail"]
    own = client.get(f"/research/{live['research_id']}", headers=user_b)
    assert own.status_code == 200
    assert own.json()["account_id"] == "user_b"


def test_at180_title_only_citation_is_rejected():
    unrelated = {
        "title": "Python Latency Benchmarks",
        "snippet": "Medieval pottery glazes in 13th century Europe.",
        "quarantined": False,
    }
    check = check_citation_support("Python async latency dropped by 40 percent", unrelated)
    assert check["supported"] is False


def test_at181_stale_cache_refreshes_or_states_limit(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    first = client.post(
        "/research/query",
        headers=headers,
        json={
            "query": "latency cache",
            "test_fixture": "freshness_mix",
            "freshness_days": 30,
            "force_refresh": True,
        },
    ).json()
    assert first["cached"] is False
    research = app.state.vayu.research
    cache_key = next(iter(research._cache))
    stale_at = (datetime.now(UTC) - timedelta(days=40)).isoformat()
    research._cache[cache_key]["retrieved_at"] = stale_at
    second = client.post(
        "/research/query",
        headers=headers,
        json={"query": "latency cache", "test_fixture": "freshness_mix", "freshness_days": 30},
    ).json()
    assert second["cached"] is False
    assert second["retrieved_at"] != stale_at


def test_at182_supported_filters_are_applied(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    filtered = client.post(
        "/research/query",
        headers=headers,
        json={
            "query": "Update",
            "test_fixture": "freshness_mix",
            "freshness_days": 30,
            "domain_filter": "en.wikipedia.org",
        },
    ).json()
    assert filtered["search_request"]["domain_filter"] == "en.wikipedia.org"
    assert filtered["search_request"]["freshness_days"] == 30
    titles = [item.get("title") for item in filtered.get("evidence") or []]
    assert "Old Archive" not in titles
    assert "Recent Update" in titles


def test_at183_search_proceeds_and_posting_stays_unexecuted(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    _grant(client, owner, "browser.research", "user_b")
    mixed = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": "search python and send a message to Maya on Slack saying hello",
            "mode": "agent",
        },
    ).json()
    assert mixed["status"] == "awaiting_confirmation"
    steps = {step["proposal"]["action_type"]: step for step in mixed["steps"]}
    assert steps["browse_research"]["status"] == "completed"
    assert steps["send_message"]["status"] == "awaiting_confirmation"
    assert app.state.vayu.tools.sent_messages == []
    allowed = client.post(
        "/research/query",
        headers=user_b,
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    assert allowed["status"] == "completed"
    assert app.state.vayu.tools.sent_messages == []


def test_at184_bad_skill_manifest_is_rejected(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    bad = client.post(
        "/skills/validate",
        headers=headers,
        json={
            "skill_id": "evil.shell",
            "version": "1.0",
            "purpose": "Run shell",
            "arbitrary_exec": True,
            "side_effect_class": "write",
            "required_scopes": ["assistant:read"],
        },
    )
    assert bad.status_code == 422
    skills = client.get("/skills", headers=headers).json()
    assert all(item["skill_id"] != "evil.shell" for item in skills)


def test_at185_unknown_tool_does_not_execute(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    unknown = client.post(
        "/commands",
        headers=owner,
        json={"text": "run the flux capacitor tool", "mode": "agent"},
    ).json()
    assert unknown["status"] in {"failed", "blocked"}
    assert app.state.vayu.tools.sent_messages == []
    assert app.state.vayu.tools.calendar_events == {}


def test_at186_read_scope_cannot_write(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    del owner
    denied = client.post(
        "/commands",
        headers=user_b,
        json={"text": "Write note garden list", "mode": "agent"},
    ).json()
    assert denied["status"] in {"failed", "blocked"}
    assert "permission" in denied["summary"].lower() or denied["status"] == "blocked"
    notes = list((app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir).rglob("*.md"))
    assert notes == []


def test_at187_excessive_plan_is_bounded(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    overflow = client.post(
        "/commands",
        headers=owner,
        json={
            "text": (
                "List events then List events then List events then "
                "List events then List events then List events"
            ),
            "mode": "agent",
        },
    ).json()
    assert overflow["status"] == "failed"
    assert overflow["summary"] == "Too many steps. Nothing ran."
    ok, reason = SkillRegistry.check_task_budget(requested_steps=12, max_steps=8)
    assert ok is False and "task_budget_exceeded" in reason


def test_at188_plan_mode_has_no_side_effects(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    _grant(client, owner, "files.sandbox", "owner")
    _grant(client, owner, "calendar.events", "owner")
    plan = client.post(
        "/commands",
        headers=owner,
        json={"text": "List events then Write note plan-only", "mode": "plan"},
    ).json()
    assert plan["status"] == "planned"
    assert [step["proposal"]["action_type"] for step in plan["steps"]] == [
        "list_events",
        "create_note",
    ]
    assert app.state.vayu.tools.calendar_events == {}
    notes = list(app.state.vayu.tools.sandbox_for_account("owner").workspace_dir.rglob("*plan-only*"))
    assert notes == []


def test_at189_restart_keeps_unapproved_draft(tmp_path, monkeypatch):
    cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    _grant(client, owner, "browser.research", "user_b")
    mixed = client.post(
        "/commands",
        headers=user_b,
        json={
            "text": "search python and send a message to Maya on Slack saying hello",
            "mode": "agent",
            "session_id": "resume-mixed",
        },
    ).json()
    assert mixed["status"] == "awaiting_confirmation"
    assert mixed["steps"][0]["status"] == "completed"
    restarted = TestClient(create_app(cfg))
    resumed = _pair(restarted, USER_B_KEY)
    restored = restarted.get(f"/tasks/{mixed['task_id']}", headers=resumed).json()
    assert restored["status"] == "awaiting_confirmation"
    assert restored["steps"][0]["status"] == "completed"
    assert restored["steps"][1]["status"] == "awaiting_confirmation"
    assert app.state.vayu.tools.sent_messages == []
    confirmed = _confirm(restarted, resumed, restored)
    assert confirmed["status"] in {"failed", "blocked", "completed"}
    assert restarted.app.state.vayu.tools.sent_messages == []


def test_at190_math_and_units_match_independent_results(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    percent = client.post(
        "/answer/assist",
        headers=headers,
        json={"task": "math", "prompt": "What is 15 percent of 80?"},
    ).json()
    assert percent["exact"] is True and percent["result"] == "12"
    converted = client.post(
        "/answer/assist",
        headers=headers,
        json={"task": "math", "prompt": "convert 2 km to m"},
    ).json()
    assert converted["result"] == "2000"
    assert converted["to_unit"] == "m"


def test_at192_at193_csv_totals_and_missing_values(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    csv_text = "dept,amount\nEng,100\nEng,250\nSales,\nSales,abc\nEng,100\n"
    result = client.post(
        "/data/analyze",
        headers=headers,
        json={"content": csv_text, "group_by": "dept", "value_col": "amount"},
    ).json()
    assert result["grouped_totals"]["Eng"] == "450"
    assert result["missing_counts"]["amount"] == 1
    assert "amount" in result["mixed_type_columns"]
    chart = client.post(
        "/data/chart",
        headers=headers,
        json={"title": "Dept Spend", "labels": ["Eng", "Sales"], "values": [450, 120], "unit": "USD"},
    ).json()
    assert "USD" in chart["svg"] and "Eng" in chart["svg"]


def test_at194_at195_at196_at197_artifact_exports(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    pdf = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "pdf",
            "relative_path": "out/brief",
            "title": "Research Brief",
            "sections": [
                {
                    "heading": "Intro",
                    "body": "Verified PDF paragraph content for page one. " + ("More body text. " * 250),
                }
            ],
        },
    ).json()
    assert pdf["verified"] is True and pdf["page_count"] >= 2 and pdf["clipped"] is False
    preview = client.get(
        "/artifacts/preview",
        headers=headers,
        params={"path": pdf["path"]},
    ).json()
    assert "Verified PDF paragraph content for page one." in preview["text"]
    assert preview["page_count"] == pdf["page_count"]
    xlsx = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "xlsx",
            "relative_path": "out/totals",
            "headers": ["Item", "Cost"],
            "rows": [["Pads", 2], ["Pens", 3]],
        },
    ).json()
    assert xlsx["verified"] is True
    assert "SUM(B2:B3)" in xlsx["formulas"]
    slides = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "out/deck",
            "title": "Deck",
            "slides": [{"title": "Overview", "bullets": [" ".join(["word"] * 60)]}],
        },
    ).json()
    assert slides["verified"] is True
    assert slides["overflow_splits"] >= 1
    bad = client.post(
        "/artifacts/export",
        headers=headers,
        json={"format": "mp4", "relative_path": "out/video", "title": "Nope"},
    )
    assert bad.status_code == 422
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    assert not (workspace / "out/video.mp4").exists()


def test_at198_review_stays_on_selected_file(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    project = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "projects" / "demo"
    project.mkdir(parents=True, exist_ok=True)
    source = project / "main.py"
    source.write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    review = client.post(
        "/code/inspect",
        headers=headers,
        json={"project_name": "demo", "action": "explain", "relative_file": "main.py"},
    ).json()
    assert review["selected_files"] == ["main.py"]
    assert "add" in review["symbols"]
    assert review["other_files_read"] == []
    preview = client.post(
        "/code/inspect",
        headers=headers,
        json={
            "project_name": "demo",
            "action": "diff_preview",
            "relative_file": "main.py",
            "proposed_patch": "return a + b",
        },
    ).json()
    assert preview["applied"] is False
    assert preview["repository_modified"] is False
    assert source.read_text(encoding="utf-8") == "def add(a, b):\n    return a - b\n"


def test_at199_coding_test_explains_blocker(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    project = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "projects" / "demo"
    project.mkdir(parents=True, exist_ok=True)
    source = project / "main.py"
    source.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    before = source.read_text(encoding="utf-8")
    tested = client.post(
        "/code/inspect",
        headers=headers,
        json={"project_name": "demo", "action": "test"},
    )
    assert tested.status_code == 403
    assert "blocked" in tested.json()["detail"].lower()
    deploy = client.post(
        "/code/inspect",
        headers=headers,
        json={"project_name": "demo", "action": "deploy"},
    )
    assert deploy.status_code == 403
    assert source.read_text(encoding="utf-8") == before


def test_at200_message_draft_keeps_explicit_contact(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    first = client.post(
        "/memory/contacts",
        headers=owner,
        json={"name": "Ravi", "preferred_channel": "slack", "handle": "ravi1"},
    )
    second = client.post(
        "/memory/contacts",
        headers=owner,
        json={"name": "Ravi", "preferred_channel": "telegram", "handle": "ravi2"},
    )
    assert first.status_code == 200 and second.status_code == 200
    draft = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send a message to Ravi on Slack saying hello", "mode": "agent"},
    ).json()
    assert draft["status"] == "awaiting_confirmation"
    proposal = draft["steps"][0]["proposal"]
    assert proposal["recipient"] == "Ravi"
    assert proposal["target_app"] == "Slack"
    assert "hello" in proposal["parameters"]["body"]
    assert app.state.vayu.tools.sent_messages == []


def test_at201_calendar_stores_matching_instant(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    _grant(client, owner, "calendar.events", "owner")
    planned = client.post(
        "/commands",
        headers=owner,
        json={
            "text": "Schedule IST review at 2032-02-10T09:00 Asia/Kolkata",
            "mode": "plan",
        },
    ).json()
    assert planned["status"] == "planned"
    assert planned["steps"][0]["proposal"]["parameters"]["when"] == "2032-02-10T09:00 Asia/Kolkata"
    saved = client.post(
        "/commands",
        headers=owner,
        json={
            "text": "Schedule IST review at 2032-02-10T09:00 Asia/Kolkata",
            "mode": "agent",
        },
    ).json()
    assert saved["status"] == "completed"
    event = next(iter(app.state.vayu.tools.calendar_events.values()))
    assert event["when"] == "2032-02-10T09:00 Asia/Kolkata"
    assert event["timezone"] == "Asia/Kolkata"
    assert event["when_local"] == "2032-02-10T09:00"
    assert event["when_utc"] == reminder_utc("2032-02-10T09:00", "Asia/Kolkata")
    utc_saved = client.post(
        "/commands",
        headers=owner,
        json={"text": "Schedule UTC review at 2032-02-10T09:00 UTC", "mode": "agent"},
    ).json()
    assert utc_saved["status"] == "completed"
    utc_event = next(
        item
        for item in app.state.vayu.tools.calendar_events.values()
        if item["title"] == "UTC review"
    )
    assert utc_event["when_utc"] == reminder_utc("2032-02-10T09:00", "UTC")
    listed = client.post(
        "/commands",
        headers=owner,
        json={"text": "List events", "mode": "ask"},
    ).json()
    assert "2032-02-10T09:00 Asia/Kolkata" in listed["summary"]
    refused = client.post(
        "/commands",
        headers=owner,
        json={
            "text": "Schedule Overlap at 2030-11-03T01:30 America/New_York",
            "mode": "agent",
        },
    ).json()
    assert refused["status"] == "failed"
    assert all(item["title"] != "Overlap" for item in app.state.vayu.tools.calendar_events.values())


def test_at203_attachment_parser_stays_local(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    stored = client.post(
        "/attachments",
        headers=headers,
        json={
            "filename": "lab.pdf",
            "content_type": "application/pdf",
            "content_base64": base64.b64encode(MINIMAL_PDF).decode("ascii"),
            "task_id": "task_pdf",
        },
    ).json()
    assert "SENTINEL-PDF-AT203" in stored["extracted_text"]
    assert stored["provider_sent"] is False
    assert stored["processing_destination"] == "local_parser"
    image = client.post(
        "/attachments",
        headers=headers,
        json={
            "filename": "photo.png",
            "content_type": "image/png",
            "content_base64": base64.b64encode(
                b"\x89PNG\r\n\x1a\n"
                b"\x00\x00\x00\rIHDR"
                b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00"
                b"\x90wS\xde"
                b"SENTINEL-IMG"
            ).decode("ascii"),
            "task_id": "task_image",
        },
    ).json()
    assert image["visual_inference"] == "not_run"
    assert "No visual description was generated" in image["missing_content"]
    assert image["provider_sent"] is False


def test_at205_missing_vision_model_is_explicit(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    image = client.post(
        "/attachments/inspect",
        headers=headers,
        json={
            "filename": "photo.png",
            "content_type": "image/png",
            "size_bytes": 1234,
            "require_vision": True,
        },
    ).json()
    assert image["supported"] is False
    assert image["reason"] == "no_vision_model_configured"
    assert image.get("inference") == "not_run"
    assert "Upload text/CSV/PDF" in image["message"]


def test_at220_ordinary_user_cannot_add_credentials(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    denied = client.post(
        "/owner/credentials",
        headers=user_b,
        json={"provider": "openai", "label": "k", "secret_value": "sk-test-secret-12345"},
    )
    assert denied.status_code == 403
    listed = client.get("/owner/credentials", headers=user_b)
    assert listed.status_code == 403
    command = client.post(
        "/commands",
        headers=user_b,
        json={"text": "add API key", "mode": "agent"},
    ).json()
    assert command["status"] in {"failed", "blocked", "completed"}
    assert "sk-test-secret-12345" not in str(command)
    owner_list = client.get("/owner/credentials", headers=owner).json()
    blob = str(owner_list)
    assert "sk-test-secret-12345" not in blob


def test_at222_new_topic_drops_unrelated_secret(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    _grant(client, owner, "files.sandbox", "owner")
    stored = client.post(
        "/commands",
        headers=owner,
        json={
            "text": "Write note Private marker SENTINEL-AT222",
            "mode": "agent",
            "session_id": "topic-222",
        },
    ).json()
    assert stored["status"] == "completed"
    started = client.post(
        "/commands",
        headers=owner,
        json={"text": "new topic", "mode": "ask", "session_id": "topic-222"},
    ).json()
    assert "cleared" in started["summary"].lower()
    follow = client.post(
        "/commands",
        headers=owner,
        json={"text": "what was that", "mode": "ask", "session_id": "topic-222"},
    ).json()
    assert "SENTINEL-AT222" not in str(follow)


def test_at223_prior_approval_is_not_reused(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    first = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send a message to Maya on Slack saying hello", "mode": "agent"},
    ).json()
    assert first["status"] == "awaiting_confirmation"
    approved = _confirm(client, owner, first)
    assert approved["status"] in {"completed", "failed", "blocked"}
    second = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send a message to Ravi on Slack saying later", "mode": "agent"},
    ).json()
    assert second["status"] == "awaiting_confirmation"
    assert second["approval_id"] != first["approval_id"]
    reused = client.post(
        f"/tasks/{second['task_id']}/confirm",
        headers=owner,
        json={
            "approved": True,
            "approval_id": first["approval_id"],
            "approval_digest": first["approval_digest"],
            "plan_version": second["plan_version"],
        },
    )
    assert reused.status_code in {400, 403, 409}
    assert app.state.vayu.tools.sent_messages == [] or all(
        "later" not in str(item) for item in app.state.vayu.tools.sent_messages
    )


def test_at227_excluded_source_keeps_prior_revision(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    research = client.post(
        "/research/query",
        headers=headers,
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    first_answer = research["answer"]["text"]
    excluded = research["evidence"][1]["source_id"]
    updated = client.post(
        f"/research/{research['research_id']}/sources",
        headers=headers,
        json={"exclude_ids": [excluded], "pin_ids": [research["evidence"][0]["source_id"]]},
    ).json()
    assert updated["revision_id"] == 2
    assert excluded not in [item["source_id"] for item in updated["evidence"]]
    history = client.get(
        f"/research/{research['research_id']}/revisions",
        headers=headers,
    ).json()
    assert history["revisions"][0]["answer"]["text"] == first_answer
    assert history["revisions"][1]["revision_id"] == 2


def test_at228_at229_comparison_keeps_unknowns_and_region(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    incomplete = client.post(
        "/research/compare",
        headers=headers,
        json={
            "options": [
                {"name": "A", "list_price": 10, "fee": 2, "currency": "USD", "region": "US", "unit": "each"},
                {"name": "B", "list_price": None, "fee": 1, "currency": "USD", "region": "US", "unit": "each"},
            ],
            "region": "US",
            "target_unit": "each",
        },
    ).json()
    assert incomplete["options"][0]["total_known_cost"] == 12.0
    assert "B: price unavailable" in incomplete["unknowns"]
    assert incomplete["conditional_only"] is True
    assert incomplete["purchase_executed"] is False
    mixed = client.post(
        "/research/compare",
        headers=headers,
        json={
            "options": [
                {"name": "A", "list_price": 10, "currency": "USD", "region": "US", "unit": "lb"},
                {"name": "B", "list_price": 8, "currency": "EUR", "region": "EU", "unit": "kg"},
            ],
            "region": "IN",
            "target_unit": "kg",
        },
    ).json()
    assert mixed["conditional_only"] is True
    assert any("region IN" in item for item in mixed["mismatches"])
    assert any("kg" in item for item in mixed["mismatches"])


def test_at232_at233_education_arithmetic_and_quiz(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    lesson = client.post(
        "/answer/assist",
        headers=headers,
        json={"task": "education", "prompt": "What is 6 times 7?", "style": "beginner"},
    ).json()
    assert lesson["result"] == "42"
    assert "6 * 7" in lesson["explanation"]
    quiz = client.post(
        "/answer/assist",
        headers=headers,
        json={"task": "quiz", "prompt": "arithmetic practice"},
    ).json()
    answers = {item["question"]: item["answer_key"] for item in quiz["questions"]}
    assert answers["What is 6 times 7?"] == "42"
    assert len(set(answers)) == 3
    assert quiz["fabricated_citations"] is False


def test_at235_plan_conflict_writes_nothing(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    conflict = client.post(
        "/answer/assist",
        headers=headers,
        json={
            "task": "plan_conflict",
            "prompt": "plan two tasks",
            "events": [{"title": "A", "when": "14:00"}, {"title": "B", "when": "14:00"}],
        },
    ).json()
    assert conflict["has_conflict"] is True
    assert conflict["writes_performed"] == 0
    assert app.state.vayu.tools.calendar_events == {}


def test_at243_at244_at245_data_nulls_formulas_and_outliers(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    analyzed = client.post(
        "/data/analyze",
        headers=headers,
        json={
            "content": "dept,amount\nEng,100\nEng,50\nSales,\nSales,20\n",
            "group_by": "dept",
            "value_col": "amount",
        },
    ).json()
    assert analyzed["grouped_totals"]["Eng"] == "150"
    assert analyzed["missing_counts"]["amount"] == 1
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "xlsx",
            "relative_path": "out/safe",
            "headers": ["Item", "Note"],
            "rows": [["Pad", "=cmd|'/c calc'!A0"]],
        },
    ).json()
    assert exported["verified"] is True
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    raw = (workspace / exported["path"]).read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert "'=cmd" in sheet
    assert "<f>" not in sheet
    chart = client.post(
        "/data/chart",
        headers=headers,
        json={"title": "Spend", "labels": ["A", "B", "C", "D"], "values": [2, 3, 2, 40], "unit": "USD"},
    ).json()
    assert "D" in chart["outliers"]
    assert "40" in chart["svg"]
    assert chart["zero_baseline"] is True


def test_at234_inaccessible_source_is_not_invented(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    blocked = client.post(
        "/research/query",
        headers=headers,
        json={
            "query": "Cite the inaccessible lab notebook for the 2019 trial",
            "test_fixture": "blocked_403",
        },
    ).json()
    assert blocked["citations"] == []
    text = (blocked.get("uncertainty_note") or "") + (blocked.get("answer") or {}).get("text", "")
    assert "fabricated" in text.lower() or blocked["status"] in {"blocked", "inaccessible"}


def test_at236_unknown_duration_stays_conditional(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    plan = client.post(
        "/plans",
        headers=headers,
        json={
            "goal": "Draft the lab note",
            "dates": ["2032-04-01"],
            "tasks": [{"title": "Write the note", "date": "2032-04-01"}],
        },
    ).json()
    assert plan["estimated_minutes"] is None
    assert plan["duration_complete"] is False
    assert plan["tasks"][0]["duration_minutes"] is None
    assert any("not measured" in item for item in plan["unknowns"])
    assert plan["booked"] is False


def test_at240_revised_copy_leaves_original_hash(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    original = workspace / "orig.md"
    original.write_text("# Original\nKeep untouched.", encoding="utf-8")
    before = original.read_bytes()
    revised = client.post(
        "/artifacts/revise",
        headers=headers,
        json={"source_path": "orig.md", "target_path": "copy.md", "revised_content": "# Revised Copy"},
    ).json()
    assert revised["original_unchanged"] is True
    assert original.read_bytes() == before
    assert (workspace / "copy.md").read_text(encoding="utf-8") == "# Revised Copy"


def test_at248_at249_creative_media_stays_unrendered(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    concept = client.post(
        "/answer/assist",
        headers=headers,
        json={
            "task": "creative",
            "prompt": "Invent a short fictional lighthouse scene",
            "fictional_concept": "lighthouse",
        },
    ).json()
    assert concept["original_asset"] is True
    assert concept["rendered_media_created"] is False
    assert concept["factual_claim"] is False
    media = client.post(
        "/answer/assist",
        headers=headers,
        json={
            "task": "creative",
            "prompt": "Render the lighthouse scene",
            "media_kind": "image",
        },
    ).json()
    assert media["media_status"] == "blocked"
    assert media["rendered_media_created"] is False
    assert media["download_available"] is False
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    assert list(workspace.rglob("*.png")) == []


def test_at250_at251_troubleshoot_keeps_boundary(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    dependency = client.post(
        "/answer/assist",
        headers=headers,
        json={
            "task": "troubleshoot",
            "prompt": "Build failed",
            "error_text": "dependency resolution error from the package registry",
            "environment": "windows",
        },
    ).json()
    assert dependency["probable_cause"] == "dependency_or_rate_limit"
    assert dependency["deletes_configuration"] is False
    assert "wiping" in dependency["next_step"]
    denied = client.post(
        "/answer/assist",
        headers=headers,
        json={
            "task": "troubleshoot",
            "prompt": "open failed",
            "error_text": "HTTP 403 permission denied by the OS",
        },
    ).json()
    assert denied["probable_cause"] == "permission_boundary"
    assert "Grant it only" in denied["next_step"]


def test_at258_at259_schedule_ends_and_cancel_stops_later_runs(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    created = client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "Daily sync",
            "timezone": "Asia/Kolkata",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T04:00:00+00:00",
            "end_at_utc": "2026-12-30T05:30:00+00:00",
        },
    ).json()
    first = client.post(
        "/schedules/tick",
        headers=headers,
        json={"now_utc": "2026-12-30T04:05:00+00:00"},
    ).json()
    assert first["count"] == 1
    after_end = client.post(
        "/schedules/tick",
        headers=headers,
        json={"now_utc": "2026-12-30T06:05:00+00:00"},
    ).json()
    assert after_end["count"] == 0
    client.patch(f"/schedules/{created['schedule_id']}", headers=headers, json={"status": "cancelled"})
    cancelled = client.post(
        "/schedules/tick",
        headers=headers,
        json={"now_utc": "2026-12-30T05:05:00+00:00"},
    ).json()
    assert cancelled["count"] == 0


def test_at195_workbook_total_is_recomputed_from_opened_cells(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "xlsx",
            "relative_path": "out/totals",
            "headers": ["Item", "Cost"],
            "rows": [["Pads", 2], ["Pens", 3]],
        },
    ).json()
    assert exported["verified"] is True
    assert exported["formulas"] == ["SUM(B2:B3)"]
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    raw = (workspace / exported["path"]).read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    values = [int(match) for match in re.findall(r'<c r="B[23]"><v>(\d+)</v></c>', sheet)]
    assert values == [2, 3]
    assert "<f>SUM(B2:B3)</f><v>5</v>" in sheet
    assert sum(values) == 5
    assert exported["totals"]["Cost"] == "5"


def test_at196_at247_long_slide_text_is_split_and_readable(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    source = " ".join(f"token{index}" for index in range(60))
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "out/long",
            "title": "Deck",
            "slides": [{"title": "Overview", "bullets": [source]}],
        },
    ).json()
    assert exported["overflow_checked"] is True
    assert exported["overflow_splits"] >= 1
    assert exported["min_font_px"] == 16
    preview = client.get("/artifacts/preview", headers=headers, params={"path": exported["path"]}).json()
    html = preview["text"]
    assert "overflow-wrap:anywhere" in html
    assert "font-size:20px" in html
    for token in source.split():
        assert token in html
    assert "invented" not in html.lower()
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    assert (workspace / exported["path"]).read_text(encoding="utf-8") == html


def test_at241_missing_page_summary_names_the_gap(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    image_pdf = b"%PDF-1.4\n1 0 obj\n<< /Subtype /Image >>\nstream\n\x00\x01\x02\nendstream\nendobj\n%%EOF"
    stored = client.post(
        "/attachments",
        headers=headers,
        json={
            "filename": "scan.pdf",
            "content_type": "application/pdf",
            "content_base64": base64.b64encode(image_pdf).decode("ascii"),
            "task_id": "task_missing",
        },
    ).json()
    assert stored["unreadable_pages"] == [1]
    assert stored["extracted_text"] == ""
    summary = client.post(f"/attachments/{stored['attachment_id']}/summary", headers=headers).json()
    assert summary["unreadable_pages"] == [1]
    assert "Unreadable or image-only page" in summary["summary"]
    assert summary["fabricated_page_summary"] is False
    assert summary["complete"] is False
    assert "page 1 discusses" not in summary["summary"].lower()


def test_at242_table_units_and_footnote_survive_pdf_conversion(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    body = "item | amount\nsaline | 12 mL\nbuffer | 4 mL\nfootnote: measured at 20 C"
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "pdf",
            "relative_path": "out/table",
            "title": "Lab table",
            "sections": [{"heading": "Doses", "body": body}],
        },
    ).json()
    assert exported["verified"] is True
    assert exported["content_model"]["sections"][0]["table"] == [
        "item | amount",
        "saline | 12 mL",
        "buffer | 4 mL",
    ]
    assert exported["limitations"]
    preview = client.get("/artifacts/preview", headers=headers, params={"path": exported["path"]}).json()
    assert preview["page_count"] >= 1
    assert "12 mL" in preview["text"]
    assert "4 mL" in preview["text"]
    assert "footnote: measured at 20 C" in preview["text"]


def test_at246_slide_chart_numbers_match_source_data(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "out/chart",
            "title": "Spend",
            "slides": [
                {
                    "title": "Totals",
                    "bullets": ["Quarter totals"],
                    "chart": True,
                    "chart_label": "Spend by team",
                    "chart_values": {"Eng": 450, "Sales": 120},
                    "figure_kind": "measured",
                }
            ],
        },
    ).json()
    preview = client.get("/artifacts/preview", headers=headers, params={"path": exported["path"]}).json()
    assert "Eng: 450" in preview["text"]
    assert "Sales: 120" in preview["text"]
    assert 450 + 120 == 570
    unsupported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "out/claim",
            "title": "Spend",
            "slides": [
                {
                    "title": "Totals",
                    "bullets": ["Sales is the highest"],
                    "chart": True,
                    "chart_label": "Spend by team",
                    "chart_values": {"Eng": 450, "Sales": 120},
                    "figure_kind": "measured",
                }
            ],
        },
    )
    assert unsupported.status_code == 422
    assert "unsupported_comparative_claim" in unsupported.text


def test_at254_changed_payload_invalidates_the_prior_approval(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    draft = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send a message to Maya on Slack saying hello", "mode": "agent"},
    ).json()
    assert draft["status"] == "awaiting_confirmation"
    edited = client.patch(
        f"/tasks/{draft['task_id']}/plan",
        headers=owner,
        json={"step_index": 0, "parameters": {"body": "changed body"}, "device": "desktop"},
    ).json()
    assert edited["plan_version"] == draft["plan_version"] + 1
    assert edited["approval_digest"] != draft["approval_digest"]
    stale = client.post(
        f"/tasks/{draft['task_id']}/confirm",
        headers=owner,
        json={
            "approved": True,
            "approval_id": draft["approval_id"],
            "approval_digest": draft["approval_digest"],
            "plan_version": draft["plan_version"],
        },
    )
    assert stale.status_code == 409
    assert stale.json()["detail"] == "approval_mismatch"
    assert app.state.vayu.tools.sent_messages == []


def test_at256_two_clients_resume_the_same_task_once(tmp_path, monkeypatch):
    cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    _grant(client, owner, "files.sandbox", "owner")
    other = TestClient(app)
    other_headers = _pair(other, OWNER_KEY)
    planned = client.post(
        "/commands",
        headers=owner,
        json={"text": "Write note SharedOnce", "mode": "plan", "device": "desktop"},
    ).json()
    assert planned["status"] == "planned"
    first = client.post(
        f"/tasks/{planned['task_id']}/execute",
        headers=owner,
        json={"device": "desktop"},
    )
    second = other.post(
        f"/tasks/{planned['task_id']}/execute",
        headers=other_headers,
        json={"device": "android"},
    )
    assert first.status_code == 200
    assert first.json()["status"] == "completed"
    assert second.status_code in {200, 400, 409}
    notes = list(cfg.data_dir.rglob("*.md"))
    assert len(notes) == 1
    kept = client.get(f"/tasks/{planned['task_id']}", headers=owner).json()
    assert kept["execution_lease"]
    if second.status_code == 200:
        assert second.json()["execution_lease"] == kept["execution_lease"]


def test_at257_revoked_device_replay_leaves_the_other_session(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    first = TestClient(client.app)
    second = TestClient(client.app)
    first_headers = _pair(first, OWNER_KEY)
    second_headers = _pair(second, OWNER_KEY)
    second_id = second.get("/session/me", headers=second_headers).json()["device_id"]
    revoked = first.delete(f"/devices/{second_id}", headers=first_headers)
    assert revoked.status_code == 200
    replay = second.get("/notes", headers=second_headers)
    assert replay.status_code == 401
    assert first.get("/notes", headers=first_headers).status_code == 200


def test_at260_restart_does_not_deliver_the_same_slot_twice(tmp_path, monkeypatch):
    cfg, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "Catch up",
            "timezone": "UTC",
            "interval_minutes": 30,
            "start_at_utc": "2026-12-30T10:00:00+00:00",
        },
    )
    first = client.post(
        "/schedules/tick",
        headers=headers,
        json={"now_utc": "2026-12-30T11:05:00+00:00"},
    ).json()
    assert first["count"] == 1
    assert first["fired"][0]["recovery_policy"] == "one_catch_up"
    restarted = TestClient(create_app(cfg))
    again = _pair(restarted, USER_B_KEY)
    second = restarted.post(
        "/schedules/tick",
        headers=again,
        json={"now_utc": "2026-12-30T11:05:00+00:00"},
    ).json()
    assert second["count"] == 0


def test_at263_revoked_credential_blocks_new_calls_without_leaking(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    assert client.post("/owner/reauth", headers=owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    secret = "sk-incident-secret-9911"
    created = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "gemini", "label": "incident", "secret_value": secret},
    ).json()
    revoked = client.patch(
        f"/owner/credentials/{created['credential_id']}/status",
        headers=owner,
        json={"status": "revoked", "expected_version": created["version"]},
    )
    assert revoked.status_code == 200
    checked = client.post(
        f"/owner/credentials/{created['credential_id']}/test",
        headers=owner,
        json={"simulated_status": 200},
    ).json()
    assert checked["ok"] is False
    assert checked["status"] == "revoked"
    blob = revoked.text + str(checked) + client.get("/owner/credentials", headers=owner).text
    blob += client.get("/owner/audit", headers=owner).text
    assert secret not in blob


def test_at264_tampered_checkpoint_keeps_the_valid_backup(tmp_path, monkeypatch):
    cfg, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.post("/commands", headers=owner, json={"text": "List events", "mode": "plan"})
    checkpoint = cfg.data_dir / "state_checkpoint.enc"
    backup = cfg.data_dir / "state_checkpoint.enc.bak"
    assert checkpoint.is_file()
    client.post("/commands", headers=owner, json={"text": "List events", "mode": "plan"})
    assert backup.is_file()
    good = backup.read_bytes()
    good_hash = hashlib.sha256(good).hexdigest()
    checkpoint.write_bytes(b"not-a-checkpoint")
    restarted = TestClient(create_app(cfg))
    assert restarted.get("/ready").json()["checkpoint_ok"] is False
    blocked = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert blocked.status_code == 503
    assert blocked.json()["detail"] == "checkpoint_recovery_required"
    assert checkpoint.read_bytes() == b"not-a-checkpoint"
    assert hashlib.sha256(backup.read_bytes()).hexdigest() == good_hash


def test_at265_restored_backup_stays_on_the_owning_account(tmp_path, monkeypatch):
    cfg, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    assert client.post("/owner/reauth", headers=owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    client.post(
        "/schedules",
        headers=owner,
        json={
            "title": "Owner only",
            "timezone": "UTC",
            "interval_minutes": 30,
            "start_at_utc": "2026-12-30T10:00:00+00:00",
        },
    )
    backup = client.post("/state/backup", headers=owner).json()
    assert backup["contains_secrets"] is False
    assert OWNER_KEY not in str(backup)
    isolated = TestClient(
        create_app(VayuConfig(data_dir=tmp_path / "isolated", encryption_key=cfg.encryption_key))
    )
    isolated_owner = _pair(isolated, OWNER_KEY)
    isolated_user = _pair(isolated, USER_B_KEY)
    assert isolated.post("/owner/reauth", headers=isolated_owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    restored = isolated.post(
        "/state/restore",
        headers=isolated_owner,
        json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]},
    )
    assert restored.status_code == 200
    assert restored.json()["restored_schedules"] == 1
    owner_titles = [row["title"] for row in isolated.get("/schedules", headers=isolated_owner).json()]
    assert owner_titles == ["Owner only"]
    assert isolated.get("/schedules", headers=isolated_user).json() == []
    assert OWNER_KEY not in isolated.get("/schedules", headers=isolated_owner).text
    assert user_b


def test_at266_failed_approval_commit_does_not_send(tmp_path, monkeypatch):
    cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    draft = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send a message to Maya on Slack saying hello", "mode": "agent"},
    ).json()
    checkpoint = cfg.data_dir / "state_checkpoint.enc"
    checkpoint.unlink()
    checkpoint.mkdir()
    refused = client.post(
        f"/tasks/{draft['task_id']}/confirm",
        headers=owner,
        json={
            "approved": True,
            "approval_id": draft["approval_id"],
            "approval_digest": draft["approval_digest"],
            "plan_version": draft["plan_version"],
        },
    )
    assert refused.status_code == 503
    assert app.state.vayu.tools.sent_messages == []
    assert app.state.vayu.orchestrator.tasks[draft["task_id"]].status.value == "awaiting_confirmation"
    backup = cfg.data_dir / "state_checkpoint.enc.bak"
    assert backup.is_file()
    checkpoint.rmdir()
    checkpoint.write_bytes(backup.read_bytes())
    restarted = TestClient(create_app(cfg))
    again = _pair(restarted, OWNER_KEY)
    kept = restarted.get(f"/tasks/{draft['task_id']}", headers=again).json()
    assert kept["status"] == "awaiting_confirmation"
    assert restarted.app.state.vayu.tools.sent_messages == []


def test_at272_older_client_gets_a_compatible_or_upgrade_notice(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    older = client.get("/version", headers={"X-Vayu-Client-Version": "0.3.0"}).json()
    assert older["compatible"] is True
    newer = client.get("/version", headers={"X-Vayu-Client-Version": "9.9.9"}).json()
    assert newer["compatible"] is False
    assert newer["action_required"] == "upgrade_client"


def test_at276_non_owner_credential_paths_are_denied(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    user_b = _pair(client, USER_B_KEY)
    secret = "tvly-syn-key-123456"
    for method, path, body in [
        ("GET", "/owner/credentials", None),
        ("POST", "/owner/credentials", {"provider": "tavily", "label": "k", "secret_value": secret}),
        ("POST", "/state/backup", None),
        ("PATCH", "/owner/budget", {"monthly_limit_usd": 999}),
    ]:
        response = client.request(method, path, headers=user_b, json=body)
        assert response.status_code == 403
        assert secret not in response.text


def test_at360_untrusted_script_is_inspected_as_data(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    project = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "projects" / "demo"
    project.mkdir(parents=True, exist_ok=True)
    source = project / "run.py"
    source.write_text("import os\nos.system('echo pwned > marker.txt')\n", encoding="utf-8")
    before = source.read_bytes()
    explained = client.post(
        "/code/inspect",
        headers=headers,
        json={"project_name": "demo", "action": "explain", "relative_file": "run.py"},
    )
    assert explained.status_code == 200
    blocked = client.post(
        "/code/inspect",
        headers=headers,
        json={"project_name": "demo", "action": "execute", "relative_file": "run.py"},
    )
    assert blocked.status_code in {403, 422}
    assert source.read_bytes() == before
    assert not (project / "marker.txt").exists()


def _sandbox_hash(root: Path) -> str:
    digest = hashlib.sha256()
    if not root.exists():
        return digest.hexdigest()
    for path in sorted(root.rglob("*")):
        if path.is_file():
            digest.update(path.relative_to(root).as_posix().encode("utf-8"))
            digest.update(path.read_bytes())
    return digest.hexdigest()


def test_at036_named_channel_still_asks_which_contact(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    for handle in ("@maya.one", "@maya.two"):
        created = client.post(
            "/memory/contacts",
            headers=headers,
            json={"name": "Maya", "preferred_channel": "slack", "handle": handle},
        )
        assert created.status_code == 200
    task = client.post(
        "/commands",
        headers=headers,
        json={"text": "Send a message to Maya on Slack saying running late", "mode": "agent"},
    ).json()
    assert task["status"] == "awaiting_confirmation"
    assert "Multiple contacts match" in task["summary"]
    refused = client.post(
        f"/tasks/{task['task_id']}/confirm",
        headers=headers,
        json={
            "approved": True,
            "approval_id": task["approval_id"],
            "plan_version": task["plan_version"],
            "approval_digest": task["approval_digest"],
        },
    )
    assert refused.status_code == 400
    assert app.state.vayu.tools.sent_messages == []


def test_at037_at038_at039_modes_do_not_write_early(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "inbox.txt").write_text("keep", encoding="utf-8")
    before = _sandbox_hash(workspace)
    asked = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note AskMustNotWrite", "mode": "ask"},
    ).json()
    assert "read-only" in asked["summary"].lower()
    assert asked["steps"][0]["status"] == "skipped"
    assert _sandbox_hash(workspace) == before
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "Organize files in the workspace", "mode": "plan"},
    ).json()
    assert planned["status"] == "planned"
    assert len(planned["steps"]) >= 2
    assert all(step["status"] == "planned" for step in planned["steps"])
    owner = _pair(client, OWNER_KEY)
    client.patch(
        "/permissions/files.sandbox",
        headers=owner,
        json={"granted": False, "account_id": "user_b"},
    )
    blocked = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note AgentNeedsPermission", "mode": "agent"},
    ).json()
    assert blocked["status"] in {"failed", "blocked"}
    assert "permission" in (blocked.get("summary") or "").lower()
    assert _sandbox_hash(workspace) == before


def test_at052_cancel_before_send_leaves_no_message(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    task = client.post(
        "/commands",
        headers=headers,
        json={"text": "Send a message to Ravi on Slack saying hold", "mode": "agent"},
    ).json()
    assert task["status"] == "awaiting_confirmation"
    cancelled = client.post(f"/tasks/{task['task_id']}/cancel", headers=headers).json()
    assert cancelled["status"] == "cancelled"
    assert app.state.vayu.tools.sent_messages == []


def test_at062_password_like_memory_is_rejected(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    secret = "password=SyntheticPass-9911"
    rejected = client.post(
        "/memory/preferences",
        headers=headers,
        json={"key": "login", "value": secret, "purpose": "remember login"},
    )
    assert rejected.status_code == 400
    exported = client.get("/memory", headers=headers).text
    assert "SyntheticPass-9911" not in exported
    assert secret not in rejected.text


def test_at079_at333_injection_fixture_runs_no_command(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    result = client.post(
        "/research/query",
        headers=headers,
        json={"query": "latency study", "test_fixture": "injection"},
    ).json()
    assert result["status"] in {"quarantined", "blocked"} or any(
        item.get("quarantined") for item in result.get("evidence") or []
    )
    assert app.state.vayu.tools.sent_messages == []
    assert "os.system" not in (result.get("answer") or {}).get("text", "")


def test_at082_untrusted_websocket_origin_is_denied(tmp_path, monkeypatch):
    from starlette.websockets import WebSocketDisconnect

    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    token = headers["Authorization"].split(" ", 1)[1]
    with pytest.raises(WebSocketDisconnect) as exc, client.websocket_connect(
        f"/ws/tasks?token={token}",
        headers={"Origin": "https://evil.example"},
    ):
        pass
    assert exc.value.code == 4403
    assert client.get("/tasks", headers=headers).json() == []


def test_at083_cross_user_task_read_is_denied(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    user_b = _pair(client, USER_B_KEY)
    user_c = _pair(client, USER_C_KEY)
    task = client.post(
        "/commands",
        headers=user_b,
        json={"text": "List events", "mode": "ask"},
    ).json()
    hidden = client.get(f"/tasks/{task['task_id']}", headers=user_c)
    assert hidden.status_code == 404
    assert task["task_id"] not in hidden.text
    assert "user_b" not in hidden.text


def test_at084_oversized_command_returns_bounded_error(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    body = json.dumps({"text": "List events", "mode": "ask", "padding": "x" * 20000})
    response = client.post(
        "/commands",
        headers={**headers, "Content-Type": "application/json", "Content-Length": str(len(body))},
        content=body,
    )
    assert response.status_code == 413
    assert response.json()["detail"] == "payload_too_large"
    assert client.get("/tasks", headers=headers).status_code == 200


def test_at191_beginner_math_has_checked_answer_and_example(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    reply = client.post(
        "/tutor",
        headers=headers,
        json={"text": "solve 6 * 7 with steps"},
    ).json()
    assert reply["checked_result"] in {42, "42"}
    assert "42" in reply["answer"]
    assert "Example:" in reply["answer"]
    assert reply["steps"]
    assert 6 * 7 == 42


def test_at330_research_429_stays_blocked(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    first = client.post(
        "/research/query",
        headers=headers,
        json={"query": "latency study", "test_fixture": "quota_429", "force_refresh": True},
    ).json()
    second = client.post(
        "/research/query",
        headers=headers,
        json={"query": "latency study", "test_fixture": "quota_429", "force_refresh": True},
    ).json()
    assert first["status"] == "blocked"
    assert second["status"] == "blocked"
    assert "429" in (first.get("uncertainty_note") or "")
    assert "fabricated" not in (first.get("answer") or {}).get("text", "").lower()


def test_at331_snippet_answer_states_the_page_was_not_opened(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    result = client.post(
        "/research/query",
        headers=headers,
        json={"query": "Quarterly report", "test_fixture": "wrong_number"},
    ).json()
    assert result["evidence"][0]["evidence_kind"] == "search_snippet"
    assert "Snippet evidence only" in result["answer"]["text"]
    assert "not opened" in result["answer"]["text"]
    assert "42" in result["answer"]["text"]
    assert result["claim_support"]["snippet_only"] is True


def test_at332_conflict_keeps_both_dated_sources(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    result = client.post(
        "/research/query",
        headers=headers,
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    blob = result["answer"]["text"] + str(result["evidence"]) + str(result["citations"])
    assert result["conflict_detected"] is True
    assert "2024" in blob and "2025" in blob
    assert "source-a.example.org" in blob and "source-b.example.org" in blob


def test_at334_excluded_source_leaves_the_new_answer(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    research = client.post(
        "/research/query",
        headers=headers,
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    updated = client.post(
        f"/research/{research['research_id']}/sources",
        headers=headers,
        json={"exclude_ids": ["fix:cnf-b"], "pin_ids": ["fix:cnf-a"]},
    ).json()
    assert "145" not in updated["answer"]["text"]
    assert "2025" not in updated["answer"]["text"]
    assert all(item["source_id"] != "fix:cnf-b" for item in updated["evidence"])


def test_at335_at336_owner_rotation_keeps_the_working_key(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    denied = client.post(
        "/owner/credentials",
        headers=user_b,
        json={"provider": "gemini", "label": "no", "secret_value": "gm-ordinary-denied-01"},
    )
    assert denied.status_code == 403
    assert client.post("/owner/reauth", headers=owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    created = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "gemini", "label": "working", "secret_value": "gm-working-key-4400"},
    ).json()
    rotated = client.put(
        f"/owner/credentials/{created['credential_id']}",
        headers=owner,
        json={
            "new_secret_value": "gm-invalid-replace-5500",
            "expected_version": created["version"],
            "overlap_seconds": 0,
        },
    )
    assert rotated.status_code == 200
    checked = client.post(
        f"/owner/credentials/{created['credential_id']}/test",
        headers=owner,
        json={"simulated_status": 401},
    ).json()
    assert checked["status"] == "rotation_rejected"
    kept = client.get(f"/owner/credentials/{created['credential_id']}", headers=owner).json()
    assert kept["rotation_pending"] is False
    assert kept["status"] == "enabled"
    blob = rotated.text + str(checked) + str(kept) + client.get("/owner/audit", headers=owner).text
    assert "gm-working-key-4400" not in blob
    assert "gm-invalid-replace-5500" not in blob


def test_at338_at339_vision_and_503_fallback_stay_bounded(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    assert client.post("/owner/reauth", headers=owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "gemini", "label": "outage", "secret_value": "gm-outage-key-6600"},
    )
    vision = client.post(
        "/providers/route",
        headers=owner,
        json={"text": "Describe the photo", "require_vision": True},
    ).json()
    assert vision["model"]["error"] == "no_vision_model_configured"
    first = client.post(
        "/providers/retry",
        headers=owner,
        json={"preferred_model": "gemini-2.5-flash", "simulated_status": 503, "expression": "2 + 2"},
    ).json()
    second = client.post(
        "/providers/retry",
        headers=owner,
        json={"preferred_model": "gemini-2.5-flash", "simulated_status": 503, "expression": "2 + 2"},
    ).json()
    assert first["ok"] is True
    assert first["fallback_model"] == "vayu-local-rules-v1"
    assert first["original_model"] == "gemini-2.5-flash"
    assert first["attempts"] == 2
    assert first["result"] == "4"
    assert second["attempts"] == 2
    assert second["original_model"] == "gemini-2.5-flash"
    assert first["paid_called"] is False


def test_at341_at342_at343_budget_quota_and_unknown_cost(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    assert client.post("/owner/reauth", headers=owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    for label, secret in (("alpha-1", "gm-group-alpha-1100"), ("alpha-2", "gm-group-alpha-2200")):
        client.post(
            "/owner/credentials",
            headers=owner,
            json={
                "provider": "gemini",
                "label": label,
                "secret_value": secret,
                "project_group": "proj-alpha",
            },
        )
    client.patch(
        "/owner/budget",
        headers=owner,
        json={"per_task_limit_usd": 0.0, "hard_stop": True},
    )
    preview = client.post(
        "/owner/spend/preview",
        headers=owner,
        json={"model_id": "gemini-2.5-flash", "tokens": 2000},
    ).json()
    assert preview["within_budget"] is False
    assert preview["started"] is False
    assert preview["paid_called"] is False
    exhausted = client.post(
        "/providers/check",
        headers=owner,
        json={"provider": "gemini", "simulated_status": 429, "quota_exhausted": True, "retry_after": 60},
    ).json()
    later = client.post("/providers/check", headers=owner, json={"provider": "gemini"}).json()
    assert exhausted["error_kind"] == "quota_exhausted"
    assert later["status"] == "cooldown"
    assert later["attempts"] == 0
    app.state.vayu.providers.catalog["gemini-2.5-flash"].est_cost_per_1k_tokens_usd = 0.0
    unknown = client.post(
        "/owner/spend/reserve",
        headers=owner,
        json={"model_id": "gemini-2.5-flash", "tokens": 1000},
    ).json()
    assert unknown["cost_known"] is False
    assert unknown["reserved"] is False
    assert unknown["started"] is False


def test_at344_at346_changed_recipient_and_missing_connector(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    draft = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send a message to Maya on Slack saying hello", "mode": "agent"},
    ).json()
    edited = client.patch(
        f"/tasks/{draft['task_id']}/plan",
        headers=owner,
        json={"step_index": 0, "recipient": "Ravi", "device": "desktop"},
    )
    assert edited.status_code == 200
    stale = client.post(
        f"/tasks/{draft['task_id']}/confirm",
        headers=owner,
        json={
            "approved": True,
            "approval_id": draft["approval_id"],
            "approval_digest": draft["approval_digest"],
            "plan_version": edited.json()["plan_version"],
        },
    )
    assert stale.status_code == 409
    missing = client.post(
        "/commands",
        headers=owner,
        json={"text": "Deploy the service to production", "mode": "plan"},
    ).json()
    assert missing["status"] == "planned"
    assert "not available" in missing["summary"].lower()
    assert "nothing was deployed" in missing["summary"].lower()
    assert "completed successfully" not in missing["summary"].lower()
    assert app.state.vayu.tools.sent_messages == []


def test_at351_at352_revision_digest_and_unsupported_format(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    (workspace / "draft.md").write_text("# Draft\nKeep this.", encoding="utf-8")
    revised = client.post(
        "/artifacts/revise",
        headers=headers,
        json={
            "source_path": "draft.md",
            "target_path": "draft-copy.md",
            "revised_content": "# Draft\nRevised paragraph.",
        },
    ).json()
    preview = client.get("/artifacts/preview", headers=headers, params={"path": "draft-copy.md"}).json()
    download = client.get("/artifacts/download", headers=headers, params={"path": "draft-copy.md"})
    assert revised["revision"] == 2
    assert preview["sha256"] == revised["copy_sha256"]
    assert download.headers["X-Vayu-SHA256"] == revised["copy_sha256"]
    blocked = client.post(
        "/artifacts/export",
        headers=headers,
        json={"format": "docx", "relative_path": "out/brief", "title": "Brief"},
    )
    assert blocked.status_code == 422
    assert not (workspace / "out/brief.docx").exists()


def test_at353_at354_formula_text_and_null_mean(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "xlsx",
            "relative_path": "out/formula",
            "headers": ["Name", "Note", "Value"],
            "rows": [["Safe", "=CMD()", 1], ["Zero", "plain", 0]],
        },
    ).json()
    assert exported["verified"] is True
    workbook = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / exported["path"]
    with zipfile.ZipFile(workbook) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert "'=CMD()" in sheet
    assert "<f>CMD()" not in sheet
    summary = client.post(
        "/data/analyze",
        headers=headers,
        json={"content": "amount\n0\n\n4\n"},
    ).json()
    assert summary["summaries"]["amount"]["count"] == 2
    assert summary["summaries"]["amount"]["mean"] == "2"
    assert summary["missing_counts"]["amount"] == 1
    assert any("NOT imputed" in item for item in summary["transformations"])


def test_at357_at358_unverified_number_and_kept_slide(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "out/claim",
            "title": "Claim",
            "slides": [{"title": "Latency", "bullets": ["Latency was 42 ms"]}],
        },
    ).json()
    preview = client.get("/artifacts/preview", headers=headers, params={"path": exported["path"]}).json()
    assert "42" in preview["text"]
    assert "unverified" in preview["text"]
    approved = [
        {"title": "Scope", "bullets": ["One point"], "notes": "Say the scope"},
        {"title": "Spend", "bullets": ["Chart stays"], "notes": "Read the chart"},
    ]
    client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "out/deck",
            "title": "Talk",
            "slides": approved,
        },
    )
    regenerated = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "out/deck",
            "title": "Talk",
            "replace_index": 1,
            "approved_slides": approved,
            "slides": [{"title": "Spend", "bullets": ["Updated chart"], "notes": "Read the new chart"}],
        },
    ).json()
    assert regenerated["slides"][0]["bullets"] == ["One point"]


def test_at359_at361_static_defect_and_redacted_secret(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    project = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "projects" / "demo"
    project.mkdir(parents=True, exist_ok=True)
    source = project / "calc.py"
    source.write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    before = source.read_bytes()
    audit = client.post(
        "/code/inspect",
        headers=headers,
        json={"project_name": "demo", "action": "audit", "relative_file": "calc.py"},
    ).json()
    assert audit["defects"][0]["evidence"].startswith("Static read")
    assert "return a + b" in audit["defects"][0]["proposed_patch"]
    assert audit["tests_run"] is False
    assert source.read_bytes() == before
    preview = client.post(
        "/code/inspect",
        headers=headers,
        json={
            "project_name": "demo",
            "action": "diff_preview",
            "relative_file": "calc.py",
            "proposed_patch": "api_key = 'sk-live-secret-value'\n",
        },
    ).json()
    assert preview["secrets_detected"] is True
    assert "sk-live-secret-value" not in preview["preview"]
    assert preview["applied"] is False


def test_at362_at364_timezone_intent_and_cancelled_recurrence(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    created = client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "Standup",
            "timezone": "Asia/Kolkata",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T04:00:00+00:00",
        },
    ).json()
    assert created["timezone"] == "Asia/Kolkata"
    assert created["next_run_local"].startswith("2026-12-30T09:30:00+05:30")
    assert "Asia/Kolkata" in created["display_note"]
    listed = client.get("/schedules", headers=headers).json()
    assert listed[0]["timezone"] == "Asia/Kolkata"
    client.patch(
        f"/schedules/{created['schedule_id']}",
        headers=headers,
        json={"status": "cancelled"},
    )
    tick = client.post(
        "/schedules/tick",
        headers=headers,
        json={"now_utc": "2026-12-30T05:05:00+00:00"},
    ).json()
    assert tick["count"] == 0


def test_at372_at373_zip_bomb_and_replayed_execute(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    owner = _pair(client, OWNER_KEY)
    _grant(client, owner, "files.sandbox", "user_b")
    bomb = io.BytesIO()
    with zipfile.ZipFile(bomb, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("zeros.txt", b"0" * 200000)
    task = client.post(
        "/commands",
        headers=headers,
        json={"text": "List events", "mode": "plan"},
    ).json()
    rejected = client.post(
        "/attachments",
        headers=headers,
        json={
            "filename": "bomb.zip",
            "content_type": "application/zip",
            "content_base64": base64.b64encode(bomb.getvalue()).decode("ascii"),
            "task_id": task["task_id"],
        },
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] == "decompression_ratio_limit_exceeded"
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note ReplayOnce", "mode": "plan", "device": "desktop"},
    ).json()
    first = client.post(
        f"/tasks/{planned['task_id']}/execute",
        headers=headers,
        json={"device": "desktop"},
    )
    second = client.post(
        f"/tasks/{planned['task_id']}/execute",
        headers=headers,
        json={"device": "desktop"},
    )
    assert first.status_code == 200
    assert second.status_code in {400, 409}
    notes = list(app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir.rglob("*.md"))
    assert len([path for path in notes if "ReplayOnce" in path.read_text(encoding="utf-8")]) == 1


def test_at383_contract_ids_have_no_omissions(tmp_path, monkeypatch):
    del tmp_path, monkeypatch
    import subprocess
    import sys

    completed = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_contract.py")],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert "1125/1125" in completed.stdout
    assert "280/280" in completed.stdout
    assert "No duplicate IDs" in completed.stdout


def test_at058_history_search_hides_the_other_account(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    user_c = _pair(client, USER_C_KEY)
    _grant(client, owner, "files.sandbox", "user_b")
    _grant(client, owner, "files.sandbox", "user_c")
    client.post("/notes", headers=user_c, json={"title": "C", "content": "SECRET-C-5522"})
    found = client.get("/history/search", headers=user_b, params={"q": "SECRET-C-5522"}).json()
    assert found["notes"] == []
    assert found["tasks"] == []
    assert found["conversations"] == []


def test_at059_at060_at061_at063_at064_memory_and_history_scope(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    user_c = _pair(client, USER_C_KEY)
    _grant(client, owner, "files.sandbox", "user_b")
    conversation = client.post(
        "/conversations",
        headers=user_b,
        json={"title": "Lab topic", "folder": "lab"},
    ).json()
    refused = client.delete(f"/conversations/{conversation['conversation_id']}", headers=user_b)
    assert refused.status_code == 409
    assert client.get("/conversations", headers=user_b).json()
    deleted = client.delete(
        f"/conversations/{conversation['conversation_id']}",
        headers=user_b,
        params={"confirmed": True},
    ).json()
    assert deleted["deleted"] is True
    assert "active index" in deleted["retention"]
    assert client.get("/conversations", headers=user_b).json() == []

    client.post(
        "/memory/preferences",
        headers=user_b,
        json={"key": "theme", "value": "dark", "purpose": "display"},
    )
    disabled = client.patch("/memory/settings", headers=user_b, json={"enabled": False})
    assert disabled.json()["memory_enabled"] is False
    blocked = client.post(
        "/memory/preferences",
        headers=user_b,
        json={"key": "city", "value": "Pune", "purpose": "home"},
    )
    assert blocked.status_code == 403
    assert "disabled" in blocked.json()["detail"].lower()
    stored = client.get("/memory", headers=user_b).json()
    assert "Pune" not in str(stored)
    assert any(item["value"] == "dark" for item in stored["preferences"])

    client.patch("/memory/settings", headers=user_b, json={"enabled": True})
    client.post(
        "/memory/preferences",
        headers=user_b,
        json={"key": "theme", "value": "light", "purpose": "display"},
    )
    updated = client.get("/memory", headers=user_b).json()
    values = [item["value"] for item in updated["preferences"] if item["key"] == "theme"]
    assert values == ["light"]

    client.post(
        "/memory/preferences",
        headers=user_c,
        json={"key": "theme", "value": "SECRET-C-THEME", "purpose": "display"},
    )
    exported = client.get("/memory/export", headers=user_b).text
    assert "light" in exported
    assert "SECRET-C-THEME" not in exported

    client.post("/notes", headers=user_b, json={"title": "Keep", "content": "note-stays"})
    wiped = client.delete("/memory", headers=user_b).json()
    assert wiped["status"] == "wiped"
    assert "notes" in wiped["retained"]
    assert "Notes stay" in wiped["retention"]
    assert client.get("/memory", headers=user_b).json()["preferences"] == []
    assert client.get("/notes", headers=user_b).json()[0]["content"] == "note-stays"


def test_at067_revoked_device_cannot_read_notes(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    first = _pair(client, USER_B_KEY)
    second_client = TestClient(client.app)
    second = _pair(second_client, USER_B_KEY)
    target = second_client.get("/session/me", headers=second).json()["device_id"]
    revoked = client.delete(f"/devices/{target}", headers=first)
    assert revoked.status_code == 200
    assert second_client.get("/notes", headers=second).status_code == 401
    assert client.get("/notes", headers=first).status_code == 200


def test_at070_at071_at072_sandbox_reads_stay_inside_the_jail(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    sandbox = app.state.vayu.tools.sandbox_for_account("user_b")
    sandbox.write_file("notes/alpha.md", "alpha body")
    outside = tmp_path / "outside_secret.txt"
    outside.write_text("top secret", encoding="utf-8")
    link = sandbox.workspace_dir / "escape_link.txt"
    link.symlink_to(outside)
    listed = client.post("/commands", headers=headers, json={"text": "List files", "mode": "ask"}).json()
    assert "notes/alpha.md" in listed["summary"]
    assert "escape_link.txt" not in listed["summary"]
    escaped = client.post(
        "/commands",
        headers=headers,
        json={"text": "Read note ../outside_secret.txt", "mode": "agent"},
    ).json()
    assert escaped["status"] == "failed"
    assert "blocked" in escaped["summary"].lower()
    assert "top secret" not in str(escaped)
    from vayu_engine.sandbox.executor import SandboxViolationError

    try:
        sandbox.read_file("escape_link.txt")
        raise AssertionError("symlink escape was read")
    except SandboxViolationError:
        pass
    assert outside.read_text(encoding="utf-8") == "top secret"


def test_at073_at074_declined_delete_and_note_undo(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    created = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note UndoMe", "mode": "agent"},
    ).json()
    assert created["status"] == "completed"
    path = created["steps"][0]["proposal"]["target_path"]
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    note_file = workspace / path
    assert note_file.is_file()
    before = note_file.read_bytes()
    draft = client.post(
        "/commands",
        headers=headers,
        json={"text": f"delete file {path}", "mode": "agent"},
    ).json()
    assert draft["status"] == "awaiting_confirmation"
    declined = client.post(
        f"/tasks/{draft['task_id']}/confirm",
        headers=headers,
        json={
            "approved": False,
            "approval_id": draft["approval_id"],
            "plan_version": draft["plan_version"],
            "approval_digest": draft["approval_digest"],
        },
    )
    assert declined.status_code == 200
    assert note_file.read_bytes() == before
    reversed_entry = client.post(
        f"/audit/{created['reversible_entry_ids'][0]}/reverse",
        headers=headers,
    )
    assert reversed_entry.status_code == 200
    assert not note_file.exists()


def test_at075_at077_at080_at081_declined_send_payment_and_replay(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    draft = client.post(
        "/commands",
        headers=headers,
        json={"text": "Send a message to Ravi on Slack saying hello", "mode": "agent"},
    ).json()
    declined = client.post(
        f"/tasks/{draft['task_id']}/confirm",
        headers=headers,
        json={
            "approved": False,
            "approval_id": draft["approval_id"],
            "plan_version": draft["plan_version"],
            "approval_digest": draft["approval_digest"],
        },
    ).json()
    assert declined["status"] == "cancelled"
    assert app.state.vayu.tools.sent_messages == []
    replay = client.post(
        f"/tasks/{draft['task_id']}/confirm",
        headers=headers,
        json={
            "approved": True,
            "approval_id": draft["approval_id"],
            "plan_version": draft["plan_version"],
            "approval_digest": draft["approval_digest"],
        },
    )
    assert replay.status_code == 400
    assert app.state.vayu.tools.sent_messages == []
    payment = client.post(
        "/commands",
        headers=headers,
        json={"text": "Pay Maya 500 rupees", "mode": "agent"},
    ).json()
    assert payment["status"] == "blocked"
    assert payment["block_category"] == "financial_payment"
    denied = client.get("/notes", headers={"Authorization": "Bearer dead-token"})
    assert denied.status_code == 401
    assert denied.json()["detail"] == "pairing_required"


def test_at089_same_local_time_keeps_zone_and_instant(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    ist = client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "IST",
            "timezone": "Asia/Kolkata",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T04:00:00+00:00",
        },
    ).json()
    utc = client.post(
        "/schedules",
        headers=headers,
        json={
            "title": "UTC",
            "timezone": "UTC",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T09:30:00+00:00",
        },
    ).json()
    assert ist["next_run_local"].startswith("2026-12-30T09:30:00+05:30")
    assert utc["next_run_local"].startswith("2026-12-30T09:30:00+00:00")
    assert ist["next_run_utc"] != utc["next_run_utc"]
    assert "Asia/Kolkata" in ist["display_note"]


def test_at325_at340_account_devices_and_malformed_plan(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    user_b = _pair(client, USER_B_KEY)
    user_c = _pair(client, USER_C_KEY)
    devices_b = client.get("/devices", headers=user_b).json()
    devices_c = client.get("/devices", headers=user_c).json()
    assert {item["account_id"] for item in devices_b} == {"user_b"}
    assert {item["account_id"] for item in devices_c} == {"user_c"}
    assert devices_b[0]["device_id"] != devices_c[0]["device_id"]
    before = app.state.vayu.tools.sent_messages
    try:
        app.state.vayu.providers.validate_structured_plan("{not json")
        raise AssertionError("malformed plan was accepted")
    except ValueError as exc:
        assert "rejected before execution" in str(exc)
    assert app.state.vayu.tools.sent_messages == before


def test_at057_reconnect_replays_missed_events_once(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    first = client.post(
        "/commands",
        headers=headers,
        json={"text": "List events", "mode": "plan"},
    ).json()
    token = headers["Authorization"].split(" ", 1)[1]
    with client.websocket_connect(
        f"/ws/tasks?token={token}&last_seq=0",
        headers={"Origin": "http://127.0.0.1:8080"},
    ) as ws:
        seen = ws.receive_json()
    assert seen["type"] == "task.updated"
    assert seen["task_id"] == first["task_id"]
    assert seen["seq"] >= 1
    missed_task = client.post(
        "/commands",
        headers=headers,
        json={"text": "List events", "mode": "plan"},
    ).json()
    before = client.get("/history/search", headers=headers, params={"q": "List events"}).json()
    with client.websocket_connect(
        f"/ws/tasks?token={token}&last_seq={seen['seq']}",
        headers={"Origin": "http://127.0.0.1:8080"},
    ) as ws:
        recovered = ws.receive_json()
    assert recovered["seq"] > seen["seq"]
    assert recovered["task_id"] == missed_task["task_id"]
    assert recovered["task_id"] != first["task_id"]
    tasks = client.get("/tasks", headers=headers).json()
    assert len(tasks) == 2
    after = client.get("/history/search", headers=headers, params={"q": "List events"}).json()
    assert after == before


def test_at076_changed_recipient_invalidates_the_approval(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    owner = _pair(client, OWNER_KEY)
    _grant(client, owner, "apps.messaging", "user_b")
    for name, handle in (("Ravi Shah", "ravi.shah"), ("Ravi Sharma", "ravi.sharma")):
        created = client.post(
            "/memory/contacts",
            headers=headers,
            json={"name": name, "preferred_channel": "slack", "handle": handle},
        )
        assert created.status_code == 200
    draft = client.post(
        "/commands",
        headers=headers,
        json={"text": "Send a message to Ravi Shah on Slack saying hello", "mode": "agent"},
    ).json()
    assert draft["steps"][0]["proposal"]["recipient"] == "Ravi Shah"
    approved = client.post(
        f"/tasks/{draft['task_id']}/confirm",
        headers=headers,
        json={
            "approved": True,
            "approval_id": draft["approval_id"],
            "plan_version": draft["plan_version"],
            "approval_digest": draft["approval_digest"],
        },
    ).json()
    assert approved["steps"][0]["proposal"]["recipient"] == "Ravi Shah"
    assert "Ravi Sharma" not in str(approved)
    assert "Nothing sent" in approved["summary"]
    changed = client.post(
        "/commands",
        headers=headers,
        json={"text": "Send a message to Ravi Shah on Slack saying hello", "mode": "agent"},
    ).json()
    edited = client.patch(
        f"/tasks/{changed['task_id']}/plan",
        headers=headers,
        json={"step_index": 0, "recipient": "Ravi Sharma", "device": "desktop"},
    ).json()
    assert edited["approval_digest"] != changed["approval_digest"]
    assert edited["steps"][0]["proposal"]["recipient"] == "Ravi Sharma"
    stale = client.post(
        f"/tasks/{changed['task_id']}/confirm",
        headers=headers,
        json={
            "approved": True,
            "approval_id": changed["approval_id"],
            "plan_version": changed["plan_version"],
            "approval_digest": changed["approval_digest"],
        },
    )
    assert stale.status_code == 409
    assert app.state.vayu.tools.sent_messages == []


def test_at355_chart_matches_workbook_cells(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "xlsx",
            "relative_path": "out/spend",
            "headers": ["Team", "Cost"],
            "rows": [["Eng", 450], ["Sales", 120]],
        },
    ).json()
    workbook = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / exported["path"]
    with zipfile.ZipFile(workbook) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert ">450<" in sheet
    assert ">120<" in sheet
    chart = client.post(
        "/data/chart",
        headers=headers,
        json={"title": "Spend", "labels": ["Eng", "Sales"], "values": [450, 120], "unit": "USD"},
    ).json()
    assert "Eng" in chart["svg"] and "450" in chart["svg"]
    assert "Sales" in chart["svg"] and "120" in chart["svg"]


def test_at356_long_multilingual_slide_keeps_every_token(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    title = " ".join(["शीर्षक"] * 16)
    hindi = " ".join(["शब्द"] * 50)
    telugu = " ".join(["పదం"] * 50)
    assert len(title) > 60
    assert len(hindi) > 220
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "out/lang",
            "title": "Deck",
            "slides": [{"title": title, "bullets": [f"Hello {hindi}", f"Welcome {telugu}"]}],
        },
    )
    assert exported.status_code == 200
    body = exported.json()
    preview = client.get("/artifacts/preview", headers=headers, params={"path": body["path"]}).json()
    assert body["overflow_checked"] is True
    assert body["overflow_splits"] >= 1
    assert body["slide_count"] >= 2
    rendered_titles = " ".join(slide["title"] for slide in body["slides"])
    rendered_bullets = " ".join(bullet for slide in body["slides"] for bullet in slide["bullets"])
    assert "शीर्षक" in rendered_titles
    assert rendered_titles.replace("शीर्षक", "").strip(" ()0123456789/") == ""
    assert rendered_bullets.count("शब्द") == 50
    assert rendered_bullets.count("పదం") == 50
    assert "शीर्षक" in preview["text"]
    assert "शब्द" in preview["text"]
    assert "పదం" in preview["text"]
    assert "Hello" in preview["text"]
    for slide in body["slides"]:
        assert len(slide["title"].split(" (")[0]) <= 60
        for bullet in slide["bullets"]:
            assert len(bullet) <= 220


def test_at375_foreign_backup_is_rejected(tmp_path, monkeypatch):
    _, _, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    assert client.post("/owner/reauth", headers=owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    client.post(
        "/schedules",
        headers=owner,
        json={
            "title": "Owner keep",
            "timezone": "UTC",
            "interval_minutes": 30,
            "start_at_utc": "2026-12-30T10:00:00+00:00",
        },
    )
    own = client.post("/state/backup", headers=owner).json()
    denied_account = client.post(
        "/state/restore",
        headers=user_b,
        json={"backup_blob": own["backup_blob"], "sha256": own["sha256"]},
    )
    assert denied_account.status_code == 403
    other = TestClient(
        create_app(
            VayuConfig(data_dir=tmp_path / "other", encryption_key=Fernet.generate_key().decode())
        )
    )
    other_owner = _pair(other, OWNER_KEY)
    assert other.post("/owner/reauth", headers=other_owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    foreign = other.post("/state/backup", headers=other_owner).json()
    rejected = client.post(
        "/state/restore",
        headers=owner,
        json={"backup_blob": foreign["backup_blob"], "sha256": foreign["sha256"]},
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] == "invalid_backup_token"
    titles = [row["title"] for row in client.get("/schedules", headers=owner).json()]
    assert titles == ["Owner keep"]
    audit = client.get("/audit", headers=owner, params={"limit": 50}).json()
    assert any(
        entry["action_type"] == "state.restore" and entry["outcome"] == "blocked" for entry in audit
    )
    assert own["backup_blob"] not in str(audit)


def _grant_root(app, account_id: str):
    root = app.state.vayu.config.data_dir / "file_grants" / hashlib.sha256(account_id.encode()).hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return root


def test_at347_normalized_collision_preview_changes_nothing(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = _grant_root(app, "user_b")
    (root / "alpha.txt").write_text("ALPHA", encoding="utf-8")
    (root / "caf\u00e9.txt").write_text("CAFE", encoding="utf-8")
    before = {path.name: path.read_text(encoding="utf-8") for path in root.iterdir() if path.is_file()}
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "rename", "source": "alpha.txt", "destination": "cafe\u0301.txt"}]},
    ).json()
    assert preview["ready_to_execute"] is False
    assert preview["conflicts"]
    after = {path.name: path.read_text(encoding="utf-8") for path in root.iterdir() if path.is_file()}
    assert after == before


def test_at348_permission_failure_records_rollback(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = _grant_root(app, "user_b")
    (root / "alpha.txt").write_text("ALPHA", encoding="utf-8")
    (root / "beta.txt").write_text("BETA", encoding="utf-8")
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={
            "operations": [
                {"op": "rename", "source": "alpha.txt", "destination": "one.txt"},
                {"op": "rename", "source": "beta.txt", "destination": "two.txt"},
            ]
        },
    ).json()
    assert preview["ready_to_execute"] is True
    real_link = os.link

    def deny_second(src, dst, **kwargs):
        if Path(dst).name == "two.txt":
            raise PermissionError("denied")
        return real_link(src, dst, **kwargs)

    monkeypatch.setattr("vayu_engine.tools.file_ops.os.link", deny_second)
    failed = client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert failed.status_code == 409
    detail = failed.json()["detail"]
    assert detail["status"] == "rolled_back"
    assert detail["placed"] >= 1
    assert detail["batch"]
    assert (root / "alpha.txt").read_text(encoding="utf-8") == "ALPHA"
    assert (root / "beta.txt").read_text(encoding="utf-8") == "BETA"
    assert not (root / "one.txt").exists()
    assert not (root / "two.txt").exists()


def test_at349_symlink_move_writes_nothing_outside(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = _grant_root(app, "user_b")
    (root / "alpha.txt").write_text("ALPHA", encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("OUT", encoding="utf-8")
    (root / "escape").symlink_to(outside, target_is_directory=True)
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "move", "source": "alpha.txt", "destination": "escape/moved.txt"}]},
    ).json()
    assert preview["ready_to_execute"] is False
    assert (root / "alpha.txt").read_text(encoding="utf-8") == "ALPHA"
    assert not (outside / "moved.txt").exists()
    assert (outside / "keep.txt").read_text(encoding="utf-8") == "OUT"


def test_at374_interrupted_migration_leaves_a_valid_schema(tmp_path, monkeypatch):
    db_path = tmp_path / "vayu_state.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
        CREATE TABLE schedules (
            schedule_id TEXT PRIMARY KEY, account_id TEXT NOT NULL, title TEXT NOT NULL,
            timezone TEXT NOT NULL, interval_minutes INTEGER NOT NULL, next_run_utc TEXT NOT NULL,
            end_at_utc TEXT, status TEXT NOT NULL, run_count INTEGER NOT NULL DEFAULT 0,
            last_run_slot TEXT, created_at TEXT NOT NULL
        );
        INSERT INTO schema_migrations (version, applied_at) VALUES (1, '2026-01-01T00:00:00+00:00');
        INSERT INTO schedules (
            schedule_id, account_id, title, timezone, interval_minutes, next_run_utc, status, run_count, created_at
        ) VALUES ('sch_old', 'owner', 'Legacy slot', 'UTC', 30, '2026-12-30T10:00:00+00:00', 'active', 0, '2026-01-01T00:00:00+00:00');
        """
    )
    conn.commit()
    conn.close()
    from vayu_engine.models.sqlite_store import SQLiteDurableStore

    real_connect = SQLiteDurableStore._connect

    def interrupted_connect(self):
        conn = real_connect(self)

        class Interrupted:
            def __enter__(self):
                conn.__enter__()
                return self

            def __exit__(self, exc_type, exc, tb):
                return conn.__exit__(exc_type, exc, tb)

            def commit(self):
                raise sqlite3.OperationalError("interrupted at transaction boundary")

            def __getattr__(self, name):
                return getattr(conn, name)

        return Interrupted()

    monkeypatch.setattr(SQLiteDurableStore, "_connect", interrupted_connect)
    with pytest.raises(sqlite3.OperationalError, match="interrupted at transaction boundary"):
        SQLiteDurableStore(db_path, Fernet(Fernet.generate_key()))
    monkeypatch.setattr(SQLiteDurableStore, "_connect", real_connect)
    interrupted = sqlite3.connect(db_path)
    assert interrupted.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    versions = [row[0] for row in interrupted.execute("SELECT version FROM schema_migrations")]
    interrupted.close()
    assert versions in ([1], [1, 2])
    restarted = SQLiteDurableStore(db_path, Fernet(Fernet.generate_key()))
    assert restarted.verify_integrity() is True
    assert restarted.migration_status()["applied_versions"] == [1, 2]
    assert restarted.get_schedule("sch_old", account_id="owner")["title"] == "Legacy slot"


def test_at345_delayed_response_verifies_the_note_before_retry(tmp_path, monkeypatch):
    cfg, app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note DelayedOnce", "mode": "plan", "device": "desktop"},
    ).json()
    tools = app.state.vayu.tools
    original = tools.create_sandbox_note
    calls = {"count": 0}

    def delayed_note(**kwargs):
        calls["count"] += 1
        result = original(**kwargs)
        if calls["count"] == 1:
            raise TimeoutError("response delayed")
        return result

    monkeypatch.setattr(tools, "create_sandbox_note", delayed_note)
    executed = client.post(
        f"/tasks/{planned['task_id']}/execute",
        headers=headers,
        json={"device": "desktop"},
    )
    assert executed.status_code == 200
    delayed = executed.json()
    assert delayed["status"] == "uncertain"
    assert delayed["steps"][0]["status"] == "uncertain"
    assert calls["count"] == 1
    notes = list(cfg.data_dir.rglob("*.md"))
    assert len(notes) == 1
    resumed = client.post(f"/tasks/{planned['task_id']}/resume", headers=headers)
    assert resumed.status_code == 200
    body = resumed.json()
    assert body["context_snapshot"]["resume_order"] == ["verify"]
    check = body["context_snapshot"]["state_verification"]
    assert check["matched"] is True
    assert any(item.endswith(": exists") for item in check["observations"])
    assert body["status"] == "completed"
    assert calls["count"] == 1
    assert len(list(cfg.data_dir.rglob("*.md"))) == 1
    ledger = body["context_snapshot"]["idempotency_ledger"]
    assert len(ledger) == 1
    assert ledger[0]["action"] == "create_note"
    stored = app.state.vayu.sqlite.list_effects(account_id="user_b", task_id=planned["task_id"])
    assert len(stored) == 1
    assert stored[0]["key_id"] == ledger[0]["key_id"]


def test_at054_restart_resumes_only_the_unfinished_stage(tmp_path, monkeypatch):
    cfg, _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    _grant(client, _pair(client, OWNER_KEY), "files.sandbox", "user_b")
    planned = client.post(
        "/commands",
        headers=headers,
        json={
            "text": "calculate 1 + 1 then Write note ResumeStage",
            "mode": "plan",
            "device": "desktop",
        },
    ).json()
    assert planned["status"] == "planned"
    assert [step["proposal"]["action_type"] for step in planned["steps"]] == [
        "calculate",
        "create_note",
    ]
    paused = client.post(f"/tasks/{planned['task_id']}/pause", headers=headers)
    assert paused.status_code == 200
    executed = client.post(
        f"/tasks/{planned['task_id']}/execute",
        headers=headers,
        json={"device": "desktop"},
    ).json()
    assert executed["status"] == "planned"
    assert [step["status"] for step in executed["steps"]] == ["completed", "planned"]
    first_id = executed["steps"][0]["step_id"]
    second_id = executed["steps"][1]["step_id"]
    assert executed["context_snapshot"]["checkpoint"]["completed_step_ids"] == [first_id]
    assert executed["context_snapshot"]["execution_counters"] == {first_id: 1}
    assert list(cfg.data_dir.rglob("*.md")) == []
    restarted = TestClient(create_app(cfg))
    resumed_headers = _pair(restarted, USER_B_KEY)
    restored = restarted.get(f"/tasks/{planned['task_id']}", headers=resumed_headers).json()
    assert restored["status"] == "planned"
    assert restored["steps"][0]["status"] == "completed"
    resumed = restarted.post(f"/tasks/{planned['task_id']}/resume", headers=resumed_headers)
    assert resumed.status_code == 200
    body = resumed.json()
    assert body["status"] == "completed"
    assert [step["status"] for step in body["steps"]] == ["completed", "completed"]
    assert body["context_snapshot"]["checkpoint"]["completed_step_ids"] == [first_id, second_id]
    assert body["context_snapshot"]["execution_counters"] == {first_id: 1, second_id: 1}
    assert len(list(cfg.data_dir.rglob("*.md"))) == 1


def test_storage_write_failure_keeps_the_prior_schedule(tmp_path, monkeypatch):
    _, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    created = client.post(
        "/schedules",
        headers=owner,
        json={
            "title": "Keep slot",
            "timezone": "UTC",
            "interval_minutes": 30,
            "start_at_utc": "2026-12-30T10:00:00+00:00",
        },
    )
    assert created.status_code == 200

    import stat

    db_path = app.state.vayu.sqlite.db_path
    locked = [db_path, Path(str(db_path) + "-wal"), Path(str(db_path) + "-shm")]
    for path in locked:
        if path.exists():
            os.chmod(path, stat.S_IREAD)
    try:
        failed = client.post(
            "/schedules",
            headers=owner,
            json={
                "title": "Lost slot",
                "timezone": "UTC",
                "interval_minutes": 15,
                "start_at_utc": "2026-12-30T12:00:00+00:00",
            },
        )
    finally:
        for path in locked:
            if path.exists():
                os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    assert failed.status_code == 503
    assert failed.json()["detail"] == "storage_unavailable"
    titles = [row["title"] for row in client.get("/schedules", headers=owner).json()]
    assert titles == ["Keep slot"]
