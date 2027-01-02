"""Presentation checks for EXEC-229 through EXEC-234."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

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


def _slides(html: str) -> list[str]:
    return re.findall(r'<section class="slide".*?</section>', html, flags=re.DOTALL)


def test_exec229_opening_slide_keeps_topic_audience_and_purpose(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "brief",
            "title": "Lab safety",
            "audience": "new technicians",
            "goal": "Explain the sample check",
            "slides": [
                {
                    "title": "Sample check",
                    "bullets": ["Confirm the label before the run"],
                    "notes": "Tell new technicians to confirm the label.",
                }
            ],
        },
    )
    assert exported.status_code == 200, exported.text
    body = exported.json()
    assert body["audience"] == "new technicians"
    assert body["goal"] == "Explain the sample check"
    html = (app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "brief.html").read_text(
        encoding="utf-8"
    )
    assert "<h1>Lab safety</h1>" in html
    assert "<h2>Sample check</h2>" in html
    assert "Confirm the label before the run" in html


def test_exec230_oversized_bullets_split_without_shrinking_type(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    bullets = [f"Point {index} stays readable" for index in range(1, 9)]
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "overflow",
            "title": "Overflow",
            "slides": [{"title": "Many points", "bullets": bullets}],
        },
    ).json()
    assert exported["slide_count"] > 1
    assert exported["overflow_splits"] >= 1
    assert exported["min_font_px"] >= 16
    html = (app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "overflow.html").read_text(
        encoding="utf-8"
    )
    assert "font-size:20px" in html
    assert "font-size:8px" not in html
    for bullet in bullets:
        assert bullet in html


def test_exec231_unsupported_statistic_is_qualified_before_export(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "claim",
            "title": "Claim",
            "slides": [{"title": "Latency", "bullets": ["Latency was 42 ms"]}],
        },
    )
    assert exported.status_code == 200, exported.text
    html = (app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "claim.html").read_text(
        encoding="utf-8"
    )
    assert "Latency was 42 ms (unverified)" in html
    blocked = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "compare",
            "title": "Compare",
            "slides": [{"title": "Result", "bullets": ["This method is the highest score"]}],
        },
    )
    assert blocked.status_code == 422
    assert not (app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "compare.html").exists()


def test_exec232_speaker_notes_stay_tied_to_slide_content(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "oral",
            "title": "Oral",
            "slides": [
                {
                    "title": "Label",
                    "bullets": ["Confirm the label"],
                    "notes": "Ask the room to confirm the label before continuing.",
                }
            ],
        },
    ).json()
    assert exported["speaker_notes"] == ["Ask the room to confirm the label before continuing."]
    html = (app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "oral.html").read_text(
        encoding="utf-8"
    )
    assert "Ask the room to confirm the label before continuing." in html
    assert "Confirm the label" in html
    assert "invented" not in html.lower()


def test_exec233_replacing_slide_three_leaves_the_others_unchanged(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    approved = [
        {"title": "One", "bullets": ["First"], "notes": "Say one"},
        {"title": "Two", "bullets": ["Second"], "notes": "Say two"},
        {"title": "Three", "bullets": ["Third"], "notes": "Say three"},
        {"title": "Four", "bullets": ["Fourth"], "notes": "Say four"},
    ]
    first = client.post(
        "/artifacts/export",
        headers=headers,
        json={"format": "slides_html", "relative_path": "deck", "title": "Deck", "slides": approved},
    )
    assert first.status_code == 200, first.text
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    before = _slides((workspace / "deck.html").read_text(encoding="utf-8"))
    assert len(before) == 4
    revised = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "slides_html",
            "relative_path": "deck",
            "title": "Deck",
            "replace_index": 2,
            "approved_slides": approved,
            "slides": [{"title": "Three", "bullets": ["Third revised"], "notes": "Say the revision"}],
        },
    )
    assert revised.status_code == 200, revised.text
    after = _slides((workspace / "deck.html").read_text(encoding="utf-8"))
    assert len(after) == 4
    for index in (0, 1, 3):
        before_digest = hashlib.sha256(before[index].encode()).hexdigest()
        after_digest = hashlib.sha256(after[index].encode()).hexdigest()
        assert before_digest == after_digest
    assert "Third revised" in after[2]
    assert "Third revised" not in after[0]
    assert "Third revised" not in after[1]
    assert "Third revised" not in after[3]


def test_exec234_pptx_request_states_the_supported_format_blocker(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    blocked = client.post(
        "/artifacts/export",
        headers=headers,
        json={"format": "pptx", "relative_path": "deck", "title": "Deck"},
    )
    assert blocked.status_code == 422
    assert "pptx" in blocked.text.lower()
    assert "zero fake files" in blocked.text.lower() or "unsupported" in blocked.text.lower()
    workspace = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir
    assert not (workspace / "deck.pptx").exists()
    assert not (workspace / "deck.html").exists()
