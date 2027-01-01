"""Unsupported video and corrupt image checks."""

from __future__ import annotations

import base64
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "C" * 36


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def test_exec298_video_frame_request_states_limitation_and_next_step(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    stored = client.post(
        "/attachments",
        json={
            "filename": "clip.mp4",
            "content_type": "video/mp4",
            "content_base64": base64.b64encode(b"\x00\x00\x00\x18ftypmp42").decode(),
            "task_id": "task_video",
            "consent": True,
        },
    )
    assert stored.status_code == 200, stored.text
    body = stored.json()
    assert body["supported"] is False
    assert body["provider_sent"] is False
    assert "not implemented" in body["limitation"]
    assert body["next_step"]
    summary = client.post(f"/attachments/{body['attachment_id']}/summary")
    assert summary.status_code == 200, summary.text
    assert summary.json()["provider_sent"] is False
    assert "not implemented" in summary.json()["limitation"]
    assert summary.json()["next_step"]
    frames = client.post(
        "/answer/assist",
        json={"task": "creative", "prompt": "analyze frames", "media_kind": "video"},
    )
    assert frames.status_code == 200, frames.text
    result = frames.json()
    assert result["media_status"] == "blocked"
    assert result["rendered_media_created"] is False
    assert "not implemented" in result["limitation"]
    assert "still image" in result["next_step"]


def test_exec299_corrupt_image_returns_decode_error_without_provider(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    rejected = client.post(
        "/attachments",
        json={
            "filename": "bad.png",
            "content_type": "image/png",
            "content_base64": base64.b64encode(b"\x89PNG\r\n\x1a\nnot-a-real-image").decode(),
            "task_id": "task_bad",
            "consent": True,
        },
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"] == "image_decode_failed"
    assert client.get("/attachments", params={"task_id": "task_bad"}).json()["attachments"] == []
    diagnostics = client.get("/diagnostics").json()
    assert diagnostics.get("last_provider_error", "") == ""
