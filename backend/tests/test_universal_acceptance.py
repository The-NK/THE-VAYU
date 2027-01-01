"""Universal offline acceptance checks for AT-162 and AT-165 through AT-213."""

from __future__ import annotations

import base64
import hashlib
import io
import re
import socket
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
            "content_base64": base64.b64encode(b"\x89PNG\r\n\x1a\nSENTINEL-IMG").decode("ascii"),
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
