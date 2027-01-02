"""Backend checks for document format honesty, slide narrative, and speaker notes."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36


def _make(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, object, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce062_docx_request_creates_no_file(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    refused = client.post(
        "/artifacts/export",
        headers=owner,
        json={"format": "docx", "relative_path": "ce062", "title": "Doc", "content": "Hello"},
    )
    assert refused.status_code == 422
    assert "zero fake files" in refused.text
    assert not list(cfg.data_dir.rglob("*.docx"))


def test_ce071_slide_narrative_follows_audience_and_duration(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    short = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "slides_html",
            "relative_path": "ce071-short",
            "title": "Deck",
            "audience": "engineers",
            "duration_minutes": 5,
            "slides": [{"title": "Overview", "bullets": ["One supported point"]}],
        },
    )
    longer = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "slides_html",
            "relative_path": "ce071-long",
            "title": "Deck",
            "audience": "engineers",
            "duration_minutes": 15,
            "slides": [{"title": "Overview", "bullets": ["One supported point"]}],
        },
    )
    assert short.status_code == 200, short.text
    assert longer.status_code == 200, longer.text
    assert short.json()["audience"] == "engineers"
    assert short.json()["narrative"] == "short"
    assert longer.json()["narrative"] == "standard"
    assert longer.json()["duration_minutes"] == 15


def test_ce073_slide_chart_uses_the_supplied_values(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    slides = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "slides_html",
            "relative_path": "ce073",
            "title": "Deck",
            "slides": [
                {
                    "title": "Counts",
                    "bullets": ["Measured counts"],
                    "chart": True,
                    "chart_label": "Count",
                    "chart_values": {"Jan": 3, "Feb": 7},
                    "figure_kind": "measured",
                }
            ],
        },
    )
    assert slides.status_code == 200, slides.text
    html = next(cfg.data_dir.rglob("ce073.html")).read_text(encoding="utf-8")
    assert "Jan" in html and "Feb" in html
    assert "3" in html and "7" in html
    missing = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "slides_html",
            "relative_path": "ce073-missing",
            "title": "Deck",
            "slides": [{"title": "Counts", "bullets": ["Measured counts"], "chart": True}],
        },
    )
    assert missing.status_code == 422
    assert not list(cfg.data_dir.rglob("ce073-missing.html"))


def test_ce074_speaker_notes_stay_distinct_from_slide_text(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    slides = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "slides_html",
            "relative_path": "ce074",
            "title": "Deck",
            "slides": [
                {
                    "title": "Overview",
                    "bullets": ["One supported point"],
                    "notes": "Say the limit before the demo.",
                }
            ],
        },
    )
    assert slides.status_code == 200, slides.text
    html = next(cfg.data_dir.rglob("ce074.html")).read_text(encoding="utf-8")
    assert "Say the limit before the demo." in html
    assert "One supported point" in html
    repeated = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "slides_html",
            "relative_path": "ce074-repeat",
            "title": "Deck",
            "slides": [
                {
                    "title": "Overview",
                    "bullets": ["One supported point"],
                    "notes": "One supported point",
                }
            ],
        },
    )
    assert repeated.status_code == 422
    assert "speaker_notes_must_not_repeat_slide_text" in repeated.text
    assert not list(cfg.data_dir.rglob("ce074-repeat.html"))
