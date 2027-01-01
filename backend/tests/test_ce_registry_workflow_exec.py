"""Backend checks for credential inventory, registry workflow, and staging docs."""

from __future__ import annotations

import io
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from pypdf import PdfReader

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.router import ProviderRouter

OWNER_KEY = "3" * 36
REPO = Path(__file__).resolve().parents[2]


def _make(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, object, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce021_numbered_credential_inventory_hides_secrets_and_keeps_gaps(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY_1", "sk-inventory-one-1111")
    monkeypatch.setenv("OPENAI_API_KEY_3", "sk-inventory-three-3333")
    monkeypatch.setenv("OPENAI_API_KEY_4", "sk-inventory-three-3333")
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    listed = client.get("/owner/credentials", headers=owner).json()["items"]
    sources = [item["source"] for item in listed if str(item.get("source", "")).startswith("env:OPENAI")]
    assert "env:OPENAI_API_KEY_1" in sources
    assert "env:OPENAI_API_KEY_3" in sources
    assert "env:OPENAI_API_KEY_2" not in sources
    assert "env:OPENAI_API_KEY_4" not in sources
    blob = str(listed)
    assert "sk-inventory-one-1111" not in blob
    assert "sk-inventory-three-3333" not in blob
    assert any(item.get("masked_hint") == "****1111" for item in listed)


def test_ce035_shared_quota_cools_the_peer_and_leaves_the_other_project(tmp_path, monkeypatch):
    router = ProviderRouter(
        active_provider="openai",
        active_model="gpt-4o-mini",
        api_key_configured=True,
        project_id="proj-alpha",
    )
    kind, cooldown, _message = router.classify_http_error(
        429,
        retry_after=90,
        quota_exhausted=True,
        provider="openai",
        model="gpt-4o-mini",
        project_id="proj-alpha",
        quota_identity="known",
    )
    assert kind.value == "quota_exhausted"
    assert cooldown is not None and cooldown >= 90
    peer, remaining = router.is_in_cooldown(
        provider="openai", model="gpt-4o", project_id="proj-alpha"
    )
    other, _ = router.is_in_cooldown(
        provider="openai", model="gpt-4o", project_id="proj-beta", quota_identity="known"
    )
    assert peer is True and remaining > 0
    assert other is False


def test_ce116_render_blueprint_is_vayu_only(tmp_path, monkeypatch):
    text = (REPO / "render.yaml").read_text(encoding="utf-8")
    assert "name: vayu-engine" in text
    assert "healthCheckPath: /health" in text
    assert "sync: false" in text
    assert "SRIT" not in text
    assert "srit" not in text.lower()


def test_ce117_deployment_docs_name_secrets_without_example_values():
    text = (REPO / "docs" / "deployment.md").read_text(encoding="utf-8")
    for name in (
        "VAYU_PAIRING_KEY",
        "VAYU_ENCRYPTION_KEY",
        "VAYU_CORS_ORIGINS",
        "TAVILY_API_KEY",
        "BRAVE_API_KEY",
        "VAYU_DATA_DIR",
    ):
        assert name in text
    assert "sk-" not in text
    assert "tvly-" not in text


def test_ce121_sourced_brief_exports_a_pdf_with_citations(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    research = client.post(
        "/research/query",
        headers=owner,
        json={"query": "json api", "test_fixture": "docs_rank", "force_refresh": True},
    ).json()
    citations = [item["url"] for item in research["evidence"] if item.get("url")]
    assert citations
    exported = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "pdf",
            "relative_path": "ce121",
            "title": "Brief",
            "sections": [
                {
                    "heading": "Finding",
                    "body": (research.get("answer") or {}).get("text", "")[:400],
                    "kind": "source",
                }
            ],
            "citations": citations[:4],
        },
    )
    assert exported.status_code == 200, exported.text
    assert exported.json()["verified"] is True
    raw = next(cfg.data_dir.rglob("ce121.pdf")).read_bytes()
    text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(raw)).pages)
    assert "https://docs.example.org/json" in text


def test_ce122_spreadsheet_total_chart_and_slides(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    summary = client.post(
        "/data/analyze",
        headers=owner,
        json={"content": "month,amount\nJan,3\nFeb,7\n"},
    ).json()
    assert summary["summaries"]["amount"]["total"] == "10"
    chart = client.post(
        "/data/chart",
        headers=owner,
        json={"title": "Amounts", "labels": ["Jan", "Feb"], "values": [3, 7], "unit": "count"},
    )
    assert chart.status_code == 200, chart.text
    assert "Jan" in chart.json()["svg"] and "Feb" in chart.json()["svg"]
    slides = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "slides_html",
            "relative_path": "ce122",
            "title": "Amounts",
            "slides": [
                {
                    "title": "Totals",
                    "bullets": ["Sheet total is 10"],
                    "chart": True,
                    "chart_label": "Amount",
                    "chart_values": {"Jan": 3, "Feb": 7},
                    "figure_kind": "measured",
                    "notes": "Read the totals from the sheet.",
                }
            ],
        },
    )
    assert slides.status_code == 200, slides.text
    html = next(cfg.data_dir.rglob("ce122.html")).read_text(encoding="utf-8")
    assert "Jan" in html and "Feb" in html


def test_bx071_draft_and_send_do_not_submit_without_confirmation(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/apps.messaging", headers=owner, json={"granted": True})
    draft = client.post(
        "/commands",
        headers=owner,
        json={"text": "Draft message to Ada saying hello", "mode": "agent"},
    ).json()
    assert draft["status"] == "completed"
    assert "Nothing was sent" in (draft.get("summary") or "")
    send = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert send["status"] == "awaiting_confirmation"
    purchase = client.post(
        "/commands",
        headers=owner,
        json={"text": "Buy a notebook for 20 rupees", "mode": "agent"},
    ).json()
    assert purchase["status"] != "completed"
    assert app.state.vayu.tools.sent_messages == []
