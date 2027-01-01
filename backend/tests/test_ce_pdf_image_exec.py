"""Backend check that a multi-page PDF embeds an image and keeps extracted text."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from pypdf import PdfReader

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.tools.exporters import encode_rgb_png

OWNER_KEY = "9" * 36


def _make(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, object, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce061_pdf_keeps_unicode_table_image_and_page_numbers(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    workspace = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir
    workspace.mkdir(parents=True, exist_ok=True)
    pixels = bytes([20, 90, 160] * 16)
    (workspace / "mark.png").write_bytes(encode_rgb_png(4, 4, pixels))
    exported = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "pdf",
            "relative_path": "out/ce061",
            "title": "Report",
            "image_path": "mark.png",
            "sections": [
                {
                    "heading": "Summary",
                    "body": "తెలుగు summary line.\n" + ("More report text for a second page. " * 30),
                },
                {"heading": "Table", "body": "Name|Score\nAda|10\nLin|12"},
            ],
        },
    )
    assert exported.status_code == 200, exported.text
    body = exported.json()
    assert body["verified"] is True
    assert body["image_embedded"] is True
    assert body["page_count"] >= 2
    pdf_path = workspace / body["path"]
    raw = pdf_path.read_bytes()
    assert b"/Subtype /Image" in raw
    reader = PdfReader(pdf_path)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "తెలుగు" in text
    assert "Ada" in text and "Lin" in text
    assert "Page 1 of" in text
    assert text.count("Summary") == 1
    assert "Figure" in text
    missing = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "pdf",
            "relative_path": "out/ce061-missing",
            "title": "Missing",
            "content": "No image",
            "image_path": "absent.png",
        },
    )
    assert missing.status_code == 422
    assert not list(app.state.vayu.config.data_dir.rglob("ce061-missing.pdf"))
