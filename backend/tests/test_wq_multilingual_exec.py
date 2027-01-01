"""Multilingual export gate: labeled UTF-8 Markdown while shaping is unimplemented."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.tools.pdf_fonts import font_for

OWNER_KEY = "3" * 36
USER_B_KEY = "4" * 36
SAMPLE = "English తెలుగు हिन्दी"
MISSING = "English 漢"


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


def _payload(**extra):
    body = {"relative_path": "out/lang", "title": "Language sample", "text": SAMPLE}
    body.update(extra)
    return body


def _markdown(app, name: str) -> str:
    return next(app.state.vayu.config.data_dir.rglob(name)).read_text(encoding="utf-8")


def test_wq249_multilingual_sample_writes_labeled_markdown(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    started = client.post(
        "/workflows/multilingual",
        headers=owner,
        json=_payload(relative_path="out/wq249"),
    )
    assert started.status_code == 200, started.text
    body = started.json()
    assert body["status"] == "completed"
    assert body["artifact"]["format"] == "md"
    assert body["artifact"]["shaping_claimed"] is False
    assert body["artifact"]["pdf_written"] is False
    assert body["artifact"]["font_license"] == "SIL Open Font License 1.1"
    text = _markdown(app, "wq249.md")
    assert "Format: UTF-8 Markdown" in text
    assert "Shaping: not claimed" in text
    assert SAMPLE in text
    assert not list(app.state.vayu.config.data_dir.rglob("wq249.pdf"))


def test_wq250_multilingual_preview_writes_nothing(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    preview = client.post(
        "/workflows/multilingual/preview",
        headers=owner,
        json=_payload(relative_path="out/wq250"),
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["written"] is False
    assert body["dispatched"] is False
    assert body["shaping_claimed"] is False
    assert body["format"] == "md"
    assert "labeled UTF-8 Markdown" in body["explanation"]
    assert not list(app.state.vayu.config.data_dir.rglob("wq250.md"))
    assert not list(app.state.vayu.config.data_dir.rglob("wq250.pdf"))


def test_wq251_missing_glyph_returns_labeled_fallback(tmp_path, monkeypatch):
    assert font_for("漢") is None
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    started = client.post(
        "/workflows/multilingual",
        headers=owner,
        json=_payload(relative_path="out/wq251", text=MISSING),
    )
    assert started.status_code == 200, started.text
    body = started.json()
    assert body["status"] == "fallback"
    assert body["artifact"]["fallback"] is True
    assert body["artifact"]["pdf_written"] is False
    text = _markdown(app, "wq251.md")
    assert "Fallback: a required glyph is unavailable" in text
    assert MISSING in text
    assert "\ufffd" not in text
    assert not list(app.state.vayu.config.data_dir.rglob("wq251.pdf"))


def test_wq252_unknown_font_url_is_refused_without_a_write(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    called = {"n": 0}

    def blocked(*_args, **_kwargs):
        called["n"] += 1
        raise AssertionError("font download attempted")

    monkeypatch.setattr("urllib.request.urlopen", blocked)
    refused = client.post(
        "/workflows/multilingual",
        headers=owner,
        json=_payload(relative_path="out/wq252", font_url="https://fonts.example.invalid/unknown.ttf"),
    )
    assert refused.status_code == 422
    assert refused.json()["detail"] == "font_source_unverified"
    assert called["n"] == 0
    assert not list(app.state.vayu.config.data_dir.rglob("wq252.md"))
    pdf = client.post(
        "/workflows/multilingual",
        headers=owner,
        json=_payload(relative_path="out/wq252-pdf", format="pdf"),
    )
    assert pdf.status_code == 422
    assert pdf.json()["detail"] == "shaping_not_implemented"
    assert not list(app.state.vayu.config.data_dir.rglob("wq252-pdf.pdf"))


def test_wq253_stop_during_font_load_writes_no_file(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    stopped = client.post(
        "/workflows/multilingual",
        headers=owner,
        json=_payload(relative_path="out/wq253", halt_during_font_load=True),
    )
    assert stopped.status_code == 200, stopped.text
    body = stopped.json()
    assert body["status"] == "fonts_checked"
    assert body["font_load_calls"] == 1
    assert body["export_count"] == 0
    assert body["font_assets"]["license"] == "SIL Open Font License 1.1"
    assert len(body["font_assets"]["fonts"]) == 3
    assert not list(app.state.vayu.config.data_dir.rglob("wq253.md"))


def test_wq254_resume_reuses_verified_fonts_and_writes_one_file(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    stopped = client.post(
        "/workflows/multilingual",
        headers=owner,
        json=_payload(relative_path="out/wq254", halt_during_font_load=True),
    ).json()
    restarted = TestClient(create_app(cfg))
    resumed_owner = _pair(restarted)
    restarted.patch("/permissions/files.sandbox", headers=resumed_owner, json={"granted": True})
    hidden = restarted.post(
        "/workflows/multilingual/resume",
        headers=_pair(restarted, USER_B_KEY),
        json={"workflow_id": stopped["workflow_id"]},
    )
    assert hidden.status_code == 404
    resumed = restarted.post(
        "/workflows/multilingual/resume",
        headers=resumed_owner,
        json={"workflow_id": stopped["workflow_id"]},
    )
    assert resumed.status_code == 200, resumed.text
    body = resumed.json()
    assert body["status"] == "completed"
    assert body["font_load_calls"] == 1
    assert body["export_count"] == 1
    assert body["artifact"]["font_hashes"] == [item["sha256"] for item in stopped["font_assets"]["fonts"]]
    again = restarted.post(
        "/workflows/multilingual/resume",
        headers=resumed_owner,
        json={"workflow_id": stopped["workflow_id"]},
    ).json()
    assert again["export_count"] == 1
    assert again["font_load_calls"] == 1


def test_wq255_repeat_after_missing_glyph_still_writes_labeled_markdown(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    failed = client.post(
        "/workflows/multilingual",
        headers=owner,
        json=_payload(relative_path="out/wq255-bad", text=MISSING),
    )
    assert failed.status_code == 200, failed.text
    assert failed.json()["status"] == "fallback"
    repeated = client.post(
        "/workflows/multilingual",
        headers=owner,
        json=_payload(relative_path="out/wq255"),
    )
    assert repeated.status_code == 200, repeated.text
    assert repeated.json()["status"] == "completed"
    assert repeated.json()["artifact"]["shaping_claimed"] is False
    text = _markdown(app, "wq255.md")
    assert SAMPLE in text
    assert "Format: UTF-8 Markdown" in text
    assert not list(app.state.vayu.config.data_dir.rglob("*.pdf"))
