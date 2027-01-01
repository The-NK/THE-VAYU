"""Research-to-PDF brief checks with parser geometry and interrupted render."""

from __future__ import annotations

import io
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from pypdf import PdfReader

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "e" * 36
USER_B_KEY = "f" * 36
SECRET = "sk-live-secret-value-7788"


def _make(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _grant(client: TestClient, headers: dict[str, str]) -> None:
    granted = client.patch("/permissions/files.sandbox", headers=headers, json={"granted": True})
    assert granted.status_code == 200, granted.text


def _pdf(app, name: str) -> tuple[bytes, PdfReader]:
    path = next(app.state.vayu.config.data_dir.rglob(name))
    raw = path.read_bytes()
    return raw, PdfReader(io.BytesIO(raw))


def test_wq241_research_pdf_keeps_headings_table_sources_and_page_size(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    started = client.post(
        "/workflows/brief",
        headers=owner,
        json={"query": "json api", "relative_path": "out/wq241", "test_fixture": "docs_rank"},
    )
    assert started.status_code == 200, started.text
    body = started.json()
    assert body["status"] == "completed"
    artifact = body["artifact"]
    assert artifact["verified"] is True
    assert artifact["page_width"] == 612
    assert artifact["page_height"] == 792
    assert artifact["clipped"] is False
    raw, reader = _pdf(app, "wq241.pdf")
    assert raw.startswith(b"%PDF")
    assert reader.pages[0].mediabox.width == 612
    assert reader.pages[0].mediabox.height == 792
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "Answer" in text and "Table" in text and "Sources" in text
    assert "https://docs.example.org/json" in text
    assert "Page 1 of" in text


def test_wq242_brief_preview_writes_no_pdf(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    preview = client.post(
        "/workflows/brief/preview",
        headers=owner,
        json={"query": "json api", "relative_path": "out/wq242", "test_fixture": "docs_rank"},
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["dispatched"] is False
    assert body["written"] is False
    assert body["sections"] == ["Answer", "Table", "Sources"]
    assert not list(app.state.vayu.config.data_dir.rglob("wq242.pdf"))


def test_wq243_long_brief_paginates_and_over_limit_writes_nothing(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    started = client.post(
        "/workflows/brief",
        headers=owner,
        json={"query": "long brief", "relative_path": "out/wq243", "test_fixture": "long_brief"},
    )
    assert started.status_code == 200, started.text
    assert started.json()["artifact"]["page_count"] >= 2
    assert started.json()["artifact"]["clipped"] is False
    refused = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "pdf",
            "relative_path": "out/wq243-limit",
            "title": "Too long",
            "content": "limit line\n" * 1000,
        },
    )
    assert refused.status_code == 422
    assert "10 pages" in refused.json()["detail"] or "100,000" in refused.json()["detail"]
    assert not list(app.state.vayu.config.data_dir.rglob("wq243-limit.pdf"))


def test_wq244_secret_source_text_is_redacted_in_the_pdf(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    started = client.post(
        "/workflows/brief",
        headers=owner,
        json={"query": "deployment note", "relative_path": "out/wq244", "test_fixture": "secret_brief"},
    )
    assert started.status_code == 200, started.text
    raw, reader = _pdf(app, "wq244.pdf")
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert SECRET not in text
    assert SECRET.encode() not in raw
    assert "[redacted]" in text


def test_wq245_stop_during_render_leaves_no_complete_pdf(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    stopped = client.post(
        "/workflows/brief",
        headers=owner,
        json={
            "query": "json api",
            "relative_path": "out/wq245",
            "test_fixture": "docs_rank",
            "halt_during_render": True,
        },
    )
    assert stopped.status_code == 200, stopped.text
    body = stopped.json()
    assert body["status"] == "interrupted"
    assert body["render_stopped"] is True
    assert body["export_count"] == 0
    assert body["artifact"] is None
    assert not list(app.state.vayu.config.data_dir.rglob("wq245.pdf"))


def test_wq246_resume_after_render_stop_writes_one_pdf(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    stopped = client.post(
        "/workflows/brief",
        headers=owner,
        json={
            "query": "json api",
            "relative_path": "out/wq246",
            "test_fixture": "docs_rank",
            "halt_during_render": True,
        },
    ).json()
    restarted = TestClient(create_app(cfg))
    resumed_owner = _pair(restarted)
    restarted.patch("/permissions/files.sandbox", headers=resumed_owner, json={"granted": True})
    hidden = restarted.get(
        "/artifacts/download",
        headers=_pair(restarted, USER_B_KEY),
        params={"path": "out/wq246.pdf"},
    )
    assert hidden.status_code == 404
    resumed = restarted.post(
        "/workflows/brief/resume",
        headers=resumed_owner,
        json={"workflow_id": stopped["workflow_id"], "test_fixture": "docs_rank"},
    )
    assert resumed.status_code == 200, resumed.text
    done = resumed.json()
    assert done["status"] == "completed"
    assert done["research_calls"] == 1
    assert done["export_count"] == 1
    downloaded = restarted.get(
        "/artifacts/download",
        headers=resumed_owner,
        params={"path": done["artifact"]["path"]},
    )
    assert downloaded.status_code == 200
    assert downloaded.content.startswith(b"%PDF")
    again = restarted.post(
        "/workflows/brief/resume",
        headers=resumed_owner,
        json={"workflow_id": stopped["workflow_id"], "test_fixture": "docs_rank"},
    ).json()
    assert again["export_count"] == 1


def test_wq247_repeat_after_render_stop_still_opens_the_pdf(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    stopped = client.post(
        "/workflows/brief",
        headers=owner,
        json={
            "query": "json api",
            "relative_path": "out/wq247-stop",
            "test_fixture": "docs_rank",
            "halt_during_render": True,
        },
    ).json()
    assert stopped["artifact"] is None
    repeated = client.post(
        "/workflows/brief",
        headers=owner,
        json={"query": "json api", "relative_path": "out/wq247", "test_fixture": "docs_rank"},
    )
    assert repeated.status_code == 200, repeated.text
    _raw, reader = _pdf(app, "wq247.pdf")
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "Sources" in text
    assert reader.pages[0].mediabox.width == 612
