"""Universal Diamond Elite backend acceptance tests (AT-165 through AT-205)."""

from __future__ import annotations

import io
import zipfile
import zlib
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.research.providers import normalize_search_results
from vayu_engine.research.retrieval import (
    RetrievalError,
    check_decompression_bounds,
    extract_pdf_pages,
)
from vayu_engine.research.search import (
    ResearchSecurityError,
    check_citation_support,
    validate_research_url,
)
from vayu_engine.skills.registry import SkillRegistry

OWNER_KEY = "O" * 36
USER_B_KEY = "B" * 36
USER_C_KEY = "C" * 36


def _make_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY},user_c:{USER_C_KEY}")
    cfg = VayuConfig(
        env="development",
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        cors_origins=("http://localhost:8080",),
    )
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    r = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_at165_general_search_disabled_honesty(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)
    caps = client.get("/research/providers", headers=hdr).json()
    assert caps["general_web_search_enabled"] is False
    assert caps["active_scope"] == "encyclopedia_and_direct_url_only"
    assert "Wikipedia" in caps["limitation_notice"]
    wiki = next(p for p in caps["providers"] if p["id"] == "wikipedia")
    assert wiki["general_web_search"] is False
    assert wiki["scope"] == "encyclopedia_only"


def test_at166_live_python_docs_retrieval(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)
    resp = client.post(
        "/research/fetch-url",
        headers=hdr,
        json={"url": "https://docs.python.org/3/"},
    )
    assert resp.status_code == 200
    data = resp.json()
    if data["retrieval_status"] == "inaccessible":
        pytest.skip("docs.python.org temporarily unreachable")
    assert data["retrieval_status"] == "retrieved"
    assert "Python" in data["title"]
    assert data["sha256"] and len(data["sha256"]) == 64
    assert len(data["sections"]) >= 1


def test_at171_deep_research_budget_and_outline(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)
    res = client.post(
        "/research/query",
        headers=hdr,
        json={"query": "Estimate study", "preset": "deep", "test_fixture": "conflict"},
    ).json()
    assert res["preset"] == "deep"
    assert res["budget"]["max_calls"] == 4
    assert len(res["outline"]) >= 3
    assert res["stop_reason"] in {"budget_reached", "evidence_collected", "insufficient_evidence"}


def test_at174_malformed_result_normalization():
    raw = [
        {"title": "Valid Source", "url": "https://docs.python.org/3/", "snippet": "Good item"},
        {"title": "Missing URL"},
        {"url": "https://example.org/no-title"},
        {"title": "Bad Scheme", "url": "http://example.org/insecure"},
        {"title": "Duplicate", "url": "https://docs.python.org/3/"},
        "not-a-dict",
    ]
    out = normalize_search_results(raw, provider_name="tavily")
    assert len(out["items"]) == 1
    assert out["rejected_malformed"] == 4


def test_at175_at176_at177_ssrf_oversize_and_archive_bomb(tmp_path, monkeypatch):
    # Redirect / private / metadata SSRF
    for bad in [
        "http://docs.python.org/3/",
        "https://127.0.0.1/admin",
        "https://169.254.169.254/latest/meta-data/",
        "https://192.168.1.10/",
        "https://localhost:8420/health",
    ]:
        with pytest.raises(ResearchSecurityError):
            validate_research_url(bad)

    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)
    assert client.post("/research/fetch-url", headers=hdr, json={"url": "https://127.0.0.1/x"}).status_code == 403

    # Oversized document guard
    over = client.post(
        "/research/fetch-url",
        headers=hdr,
        json={"url": "https://docs.python.org/3/", "max_bytes": 1024},
    ).json()
    if over["retrieval_status"] != "inaccessible":
        assert over["retrieval_status"] == "oversized"

    # Archive / decompression bomb (>20x ratio)
    bomb = zlib.compress(b"A" * 100_000, level=9)
    with pytest.raises(RetrievalError, match="decompression_"):
        check_decompression_bounds(bomb, max_output_bytes=200_000, max_ratio=20.0)


def test_at180_citation_missing_support():
    ev = {"title": "Python Latency Benchmarks", "snippet": "Medieval pottery glazes in 13th century Europe.", "quarantined": False}
    check = check_citation_support("Python async latency dropped by 40 percent", ev)
    assert check["supported"] is False
    assert check["reason"] == "title_only_or_unrelated_excerpt"

    good_ev = {"title": "Benchmarks", "snippet": "Python async latency dropped by 40 percent in version 3.12.", "quarantined": False}
    assert check_citation_support("Python async latency dropped by 40 percent", good_ev)["supported"] is True


def test_at184_at187_skill_manifest_and_task_budget(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)

    skills = client.get("/skills", headers=hdr).json()
    assert any(s["skill_id"] == "research.wikipedia" for s in skills)
    assert any(s["skill_id"] == "research.general_web" and not s["available"] for s in skills)

    # Reject arbitrary exec and unrecognized scope
    bad1 = client.post(
        "/skills/validate",
        headers=hdr,
        json={
            "skill_id": "evil.shell",
            "version": "1.0",
            "purpose": "Run shell",
            "arbitrary_exec": True,
            "side_effect_class": "write",
            "required_scopes": ["assistant:read"],
        },
    )
    assert bad1.status_code == 422
    bad2 = client.post(
        "/skills/validate",
        headers=hdr,
        json={
            "skill_id": "bad.scope",
            "version": "1.0",
            "purpose": "Escalate",
            "side_effect_class": "write",
            "required_scopes": ["root:sudo"],
        },
    )
    assert bad2.status_code == 422

    ok, reason = SkillRegistry.check_task_budget(requested_steps=12, max_steps=8)
    assert ok is False and "task_budget_exceeded" in reason


def test_at190_at191_math_and_education(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)

    math_res = client.post("/answer/assist", headers=hdr, json={"task": "math", "prompt": "0.1 + 0.2"}).json()
    assert math_res["exact"] is True and math_res["result"] == "0.3"
    phrase = client.post(
        "/answer/assist", headers=hdr, json={"task": "math", "prompt": "What is 2 + 2?"}
    ).json()
    assert phrase["exact"] is True and phrase["result"] == "4"

    edu = client.post("/answer/assist", headers=hdr, json={"task": "education", "prompt": "Linear equations"}).json()
    assert edu["style"] == "step_by_step" and edu["illustrative_only"] is True


def test_at192_at193_csv_analysis_and_svg_chart(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)

    csv_text = "dept,amount\nEng,100\nEng,250\nSales,\nSales,abc\nEng,100\n"
    res = client.post(
        "/data/analyze",
        headers=hdr,
        json={"content": csv_text, "group_by": "dept", "value_col": "amount"},
    ).json()
    assert res["missing_counts"]["amount"] == 1
    assert "amount" in res["mixed_type_columns"]
    assert res["duplicate_rows"] == 1
    assert res["grouped_totals"]["Eng"] == "450"

    chart = client.post(
        "/data/chart",
        headers=hdr,
        json={"title": "Dept Spend", "labels": ["Eng", "Sales"], "values": [450, 120], "unit": "USD"},
    ).json()
    assert "<svg" in chart["svg"] and "USD" in chart["svg"] and chart["zero_baseline"] is True


def test_at172_at194_at195_at196_at197_real_exporters(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)

    # Real PDF export & read-back (AT-172, AT-194)
    pdf_res = client.post(
        "/artifacts/export",
        headers=hdr,
        json={
            "format": "pdf",
            "relative_path": "out/brief",
            "title": "Research Brief",
            "sections": [{"heading": "Intro", "body": "Verified PDF paragraph content for page one."}],
            "citations": ["https://docs.python.org/3/"],
        },
    ).json()
    assert pdf_res["verified"] is True and pdf_res["page_count"] >= 1
    raw_pdf = (app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "out/brief.pdf").read_bytes()
    parsed = extract_pdf_pages(raw_pdf)
    assert "Verified PDF paragraph" in parsed["pages"][0]["text"]
    assert parsed["pages"][0]["locator"] == "page_1"

    # Real XLSX export with =SUM formula & injection sanitization (AT-195)
    xlsx_res = client.post(
        "/artifacts/export",
        headers=hdr,
        json={
            "format": "xlsx",
            "relative_path": "out/totals",
            "sheet_name": "Budget",
            "headers": ["Item", "Cost"],
            "rows": [["=CMD|'/C calc'!A0", 10], ["Hosting", 25.5]],
        },
    ).json()
    assert xlsx_res["verified"] is True
    assert "SUM(B2:B3)" in xlsx_res["formulas"]
    assert xlsx_res["totals"]["Cost"] == "35.5"
    raw_xlsx = (app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "out/totals.xlsx").read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw_xlsx), "r") as zf:
        sheet_xml = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
        assert "'=CMD" in sheet_xml
        assert "<f>SUM(B2:B3)</f>" in sheet_xml

    # Overflow-splitting HTML slide deck (AT-196)
    long_para = " ".join(["word"] * 60)
    slides_res = client.post(
        "/artifacts/export",
        headers=hdr,
        json={
            "format": "slides_html",
            "relative_path": "out/deck",
            "title": "Deck",
            "slides": [{"title": "Overview", "bullets": [long_para], "notes": "Speaker note"}],
        },
    ).json()
    assert slides_res["verified"] is True
    assert slides_res["overflow_splits"] >= 1

    # Unsupported media format honestly rejected (AT-197)
    bad = client.post(
        "/artifacts/export",
        headers=hdr,
        json={"format": "mp4", "relative_path": "out/video", "title": "Nope"},
    )
    assert bad.status_code == 422
    assert not (app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "out/video.mp4").exists()

    kept = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "out/totals.xlsx"
    before = kept.read_bytes()
    mixed = client.post(
        "/artifacts/export",
        headers=hdr,
        json={
            "format": "xlsx",
            "relative_path": "out/mixed",
            "headers": ["Item", "Cost"],
            "rows": [["Pads", 2], ["Pens", "two"]],
        },
    )
    assert mixed.status_code == 422
    assert "Cost" in mixed.json()["detail"] and "row 3" in mixed.json()["detail"]
    assert not (app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "out/mixed.xlsx").exists()
    assert kept.read_bytes() == before


def test_at202_at205_notes_acl_and_no_vision_honesty(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    b_hdr = _pair(client, USER_B_KEY)
    c_hdr = _pair(client, USER_C_KEY)
    owner_hdr = _pair(client, OWNER_KEY)
    assert (
        client.patch(
            "/permissions/files.sandbox",
            headers=owner_hdr,
            json={"granted": True, "account_id": "user_b"},
        ).status_code
        == 200
    )

    created = client.post(
        "/notes", headers=b_hdr, json={"title": "Private B", "content": "alpha private project note", "tags": ["work"]}
    )
    assert created.status_code == 200
    created_id = created.json()["note_id"]
    assert len(client.get("/notes?q=alpha", headers=b_hdr).json()) == 1
    assert len(client.get("/notes?q=alpha", headers=c_hdr).json()) == 0
    foreign = client.patch(
        f"/notes/{created_id}", headers=c_hdr, json={"title": "Hack", "expected_revision": 1}
    )
    missing = client.patch(
        "/notes/note_missing", headers=c_hdr, json={"title": "Hack", "expected_revision": 1}
    )
    assert foreign.status_code == 404
    assert missing.status_code == 404
    assert foreign.json()["detail"] == missing.json()["detail"]
    assert client.get("/notes?q=alpha", headers=b_hdr).json()[0]["title"] == "Private B"

    topic = client.post("/conversations", headers=b_hdr, json={"title": "Private thread"})
    assert topic.status_code == 200
    topic_id = topic.json()["conversation_id"]
    foreign_topic = client.patch(f"/conversations/{topic_id}", headers=c_hdr, json={"title": "Hack"})
    missing_topic = client.patch("/conversations/conv_missing", headers=c_hdr, json={"title": "Hack"})
    assert foreign_topic.status_code == 404
    assert missing_topic.status_code == 404
    assert foreign_topic.json()["detail"] == missing_topic.json()["detail"]
    assert client.get("/conversations", headers=b_hdr).json()[0]["title"] == "Private thread"

    img = client.post(
        "/attachments/inspect",
        headers=b_hdr,
        json={
            "filename": "photo.png",
            "content_type": "image/png",
            "size_bytes": 1234,
            "require_vision": True,
        },
    ).json()
    assert img["supported"] is False
    assert img["reason"] == "no_vision_model_configured"


def test_general_search_adapter_failover_and_honest_fallback(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    owner_hdr = _pair(client, OWNER_KEY)
    b_hdr = _pair(client, USER_B_KEY)

    # Confirm initial disabled state
    assert client.get("/research/providers", headers=b_hdr).json()["general_web_search_enabled"] is False

    # Add synthetic Tavily key via owner vault -> flips general_web_search_enabled to True
    fake_tavily = "tvly-synthetic-test-key-0001"
    fake_brave = "BSA-synthetic-test-key-0002"
    assert client.post("/owner/reauth", headers=owner_hdr, json={"pairing_key": OWNER_KEY}).status_code == 200
    assert (
        client.post(
            "/owner/credentials",
            headers=owner_hdr,
            json={"provider": "tavily", "label": "Tavily Test", "secret_value": fake_tavily},
        ).status_code
        == 200
    )
    assert client.get("/research/providers", headers=b_hdr).json()["general_web_search_enabled"] is True

    # Stub adapters (zero network cost) verifying key passed cleanly and never leaked
    class _OkTavily:
        def search(self, req, *, api_key):
            assert api_key == fake_tavily
            return [
                {
                    "title": "Official Docs",
                    "url": "https://docs.example.org/guide",
                    "domain": "docs.example.org",
                    "snippet": "Verified 2026 release note from docs.example.org.",
                    "published_at": "2026-12-01T00:00:00+00:00",
                    "source_id": "tavily:1",
                    "trust_tier": "general_web",
                }
            ]

    class _FailTavily:
        def search(self, req, *, api_key):
            raise RuntimeError(f"upstream_503_{api_key}")

    class _OkBrave:
        def search(self, req, *, api_key):
            assert api_key == fake_brave
            return [
                {
                    "title": "Brave Backup Source",
                    "url": "https://brave-result.example.org/article",
                    "domain": "brave-result.example.org",
                    "snippet": "Multi-domain Brave result confirming 42 nodes.",
                    "published_at": "2026-12-02T00:00:00+00:00",
                    "source_id": "brave:1",
                    "trust_tier": "general_web",
                }
            ]

    class _StubWiki:
        def search(self, query, *, limit=4, page=1, locale="en"):
            return [
                {
                    "title": "Fallback Wiki",
                    "url": "https://en.wikipedia.org/wiki/Python_(programming_language)",
                    "domain": "en.wikipedia.org",
                    "snippet": "Encyclopedia fallback entry.",
                    "published_at": "2026-12-01T00:00:00+00:00",
                    "source_id": "wiki:99",
                    "trust_tier": "public_encyclopedia",
                }
            ]

    rt_research = app.state.vayu.research
    rt_research._tavily_adapter = _OkTavily()
    rt_research.live_provider = _StubWiki()

    r1 = client.post("/research/query", headers=b_hdr, json={"query": "release note", "force_refresh": True}).json()
    assert r1["source_mode"] == "tavily"
    assert r1["provider_used"] == "tavily"
    assert r1["general_web_search_used"] is True
    assert r1["fallback_used"] is False
    assert r1["scope"] == "general_web"
    assert fake_tavily not in str(r1)

    # Tavily failure without Brave -> honest fallback_wikipedia (NOT general web search)
    rt_research._tavily_adapter = _FailTavily()
    r2 = client.post("/research/query", headers=b_hdr, json={"query": "fallback test", "force_refresh": True}).json()
    assert r2["source_mode"] == "fallback_wikipedia"
    assert r2["provider_used"] == "wikipedia"
    assert r2["general_web_search_used"] is False
    assert r2["fallback_used"] is True
    assert fake_tavily not in str(r2)

    # Same failure with require_general_search=True -> honest unavailable
    r3 = client.post(
        "/research/query",
        headers=b_hdr,
        json={"query": "strict general", "require_general_search": True, "force_refresh": True},
    ).json()
    assert r3["status"] == "unavailable"
    assert r3["general_web_search_used"] is False
    assert fake_tavily not in str(r3)

    # Add Brave key -> Tavily fails over cleanly to Brave
    assert (
        client.post(
            "/owner/credentials",
            headers=owner_hdr,
            json={"provider": "brave", "label": "Brave Test", "secret_value": fake_brave},
        ).status_code
        == 200
    )
    rt_research._brave_adapter = _OkBrave()
    r4 = client.post("/research/query", headers=b_hdr, json={"query": "brave failover", "force_refresh": True}).json()
    assert r4["source_mode"] == "brave"
    assert r4["provider_used"] == "brave"
    assert r4["general_web_search_used"] is True
    assert r4["fallback_used"] is True
    assert fake_tavily not in str(r4) and fake_brave not in str(r4)



def test_pdf_paginates_without_clipping_or_substituting(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    payload = {
        "format": "pdf",
        "relative_path": "report",
        "title": "Summary",
        "content": "W" * 8200 + " Last marker",
    }
    response = client.post("/artifacts/export", headers=headers, json=payload).json()
    assert response["verified"] and response["page_count"] == 3
    path = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "report.pdf"
    raw = path.read_bytes()
    lines = [line[1:-7] for line in raw.splitlines() if line.endswith(b") Tj T*")]
    assert b" ".join(lines).strip().endswith(b"Last marker") and b"Page 3 of 3" in raw
    for fragment in raw.splitlines():
        if fragment.endswith(b"Tj T*"):
            assert len(fragment) <= 84
    payload["sections"] = [{"body": "line\n" * 500}]
    rejected = client.post("/artifacts/export", headers=headers, json=payload)
    assert rejected.status_code == 422
    assert path.read_bytes() == raw
    for sample in ("తెలుగు", "हिन्दी"):
        payload["relative_path"] = "indic-sample"
        payload["sections"] = [{"body": sample}]
        exported = client.post("/artifacts/export", headers=headers, json=payload)
        assert exported.status_code == 200, exported.text
        assert exported.json()["verified"] is True
    payload["relative_path"] = "indic-sample"
    payload["sections"] = [{"body": "中文"}]
    rejected_unicode = client.post("/artifacts/export", headers=headers, json=payload)
    assert rejected_unicode.status_code == 422
    assert "cannot render" in rejected_unicode.text
