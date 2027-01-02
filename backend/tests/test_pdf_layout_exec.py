"""PDF reflow, table wrap, heading page breaks, unsupported format, and revision digest."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from pypdf import PdfReader

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "H" * 36
USER_B_KEY = "I" * 36


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _owner_and_user(client: TestClient) -> dict[str, str]:
    owner = _pair(client, OWNER_KEY)
    user = _pair(client, USER_B_KEY)
    granted = client.patch(
        "/permissions/files.sandbox",
        headers=owner,
        json={"granted": True, "account_id": "user_b"},
    )
    if granted.status_code != 200:
        client.patch("/permissions/files.sandbox", headers=user, json={"granted": True})
    return user


def _pdf_pages(app, name: str) -> list[str]:
    raw = next(app.state.vayu.config.data_dir.rglob(name)).read_bytes()
    reader = PdfReader(io.BytesIO(raw))
    return [page.extract_text() or "" for page in reader.pages]


def test_exec217_long_paragraph_reflows_without_clipping(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _owner_and_user(client)
    body = " ".join(["reflow"] * 80) + " ENDMARK"
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "pdf",
            "relative_path": "longpara",
            "title": "Long paragraph",
            "sections": [{"heading": "Body", "body": body}],
        },
    )
    assert exported.status_code == 200, exported.text
    assert exported.json()["verified"] is True
    assert exported.json()["clipped"] is False
    text = "\n".join(_pdf_pages(app, "longpara.pdf"))
    assert text.count("reflow") == 80
    assert "ENDMARK" in text


def test_exec219_wide_table_row_wraps_and_keeps_every_cell(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _owner_and_user(client)
    wide = " | ".join(f"Column{index}ValueThatIsLong" for index in range(8))
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "pdf",
            "relative_path": "widetable",
            "title": "Wide table",
            "sections": [{"heading": "Grid", "body": "name | amount\n" + wide}],
        },
    )
    assert exported.status_code == 200, exported.text
    text = "\n".join(_pdf_pages(app, "widetable.pdf"))
    for index in range(8):
        assert f"Column{index}ValueThatIsLong" in text
    assert exported.json()["overflow"] is False


def test_exec220_heading_stays_with_the_following_sentence(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _owner_and_user(client)
    filler = "\n".join(f"Line {index:02d}" for index in range(1, 39))
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "pdf",
            "relative_path": "edge",
            "title": "Edge",
            "sections": [
                {"heading": "Opening", "body": filler},
                {"heading": "Closing heading", "body": "Body stays with heading."},
            ],
        },
    )
    assert exported.status_code == 200, exported.text
    pages = _pdf_pages(app, "edge.pdf")
    assert len(pages) >= 2
    joined = [" ".join(page.split()) for page in pages]
    assert not any(page.rstrip().endswith("Closing heading") for page in joined)
    assert any("Closing heading" in page and "Body stays with heading." in page for page in joined)


def test_exec221_unsupported_formats_write_no_mislabeled_file(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _owner_and_user(client)
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    for fmt in ("docx", "pptx"):
        blocked = client.post(
            "/artifacts/export",
            headers=headers,
            json={"format": fmt, "relative_path": f"out/brief-{fmt}", "title": "Brief"},
        )
        assert blocked.status_code == 422
        assert not (workspace / f"out/brief-{fmt}.{fmt}").exists()
        assert not (workspace / f"out/brief-{fmt}.pdf").exists()


def test_exec222_revised_section_title_matches_preview_and_download(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _owner_and_user(client)
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "draft.md").write_text("# Old title\nKeep this.", encoding="utf-8")
    revised = client.post(
        "/artifacts/revise",
        headers=headers,
        json={
            "source_path": "draft.md",
            "target_path": "draft-copy.md",
            "revised_content": "# New title\nKeep this.",
        },
    )
    assert revised.status_code == 200, revised.text
    body = revised.json()
    preview = client.get("/artifacts/preview", headers=headers, params={"path": "draft-copy.md"}).json()
    download = client.get("/artifacts/download", headers=headers, params={"path": "draft-copy.md"})
    assert "New title" in preview["text"]
    assert "Old title" not in preview["text"]
    assert preview["sha256"] == body["copy_sha256"]
    assert download.headers["X-Vayu-SHA256"] == body["copy_sha256"]
    assert (workspace / "draft.md").read_text(encoding="utf-8") == "# Old title\nKeep this."
