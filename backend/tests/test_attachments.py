"""Scoped local attachments, parser limits, and honest missing content."""

from __future__ import annotations

import base64
import io
import wave
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36
USER_KEY = "Z" * 36

MINIMAL_PDF = b"""%PDF-1.4
1 0 obj << /Type /Page >> endobj
2 0 obj << /Length 52 >>
stream
BT /F1 12 Tf (Sample page text 12 mL) Tj ET
endstream
endobj
%%EOF
"""


def _wav() -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", ""))
        audio.writeframes(bytes(1600))
    return out.getvalue()


@pytest.fixture
def clients(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    owner = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user = TestClient(app)
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    return owner, user


def _store(client: TestClient, **overrides):
    payload = {
        "filename": "lab.txt",
        "content_type": "text/plain",
        "content_base64": base64.b64encode(b"Sample 7 used 12 mL").decode("ascii"),
        "task_id": "task_lab",
        "consent": False,
    }
    payload.update(overrides)
    return client.post("/attachments", json=payload)


def test_capabilities_and_limits_stay_local(clients):
    owner, _user = clients
    caps = owner.get("/capabilities").json()["attachments"]
    assert caps["document"]["status"] == "local_parser"
    assert caps["vision"]["inference"] == "not_run"
    assert caps["vision"]["status"] in {"unavailable", "not_verified"}
    assert caps["audio"]["consent_required"] is True

    huge = owner.post(
        "/attachments",
        json={
            "filename": "big.txt",
            "content_type": "text/plain",
            "content_base64": base64.b64encode(b"a" * (5 * 1024 * 1024 + 1)).decode("ascii"),
            "task_id": "task_lab",
        },
    )
    assert huge.status_code == 413
    blocked = _store(
        owner,
        filename="tool.exe",
        content_type="application/x-msdownload",
        content_base64=base64.b64encode(b"MZ").decode("ascii"),
    )
    assert blocked.status_code == 422
    assert blocked.json()["detail"] == "unsupported_content_type"
    unsafe = _store(owner, filename="../secret.txt")
    assert unsafe.status_code == 422


def test_preview_scope_cancel_and_remove(clients):
    owner, user = clients
    stored = _store(owner).json()
    assert stored["extracted_text"] == "Sample 7 used 12 mL"
    assert stored["source_kind"] == "extracted_document_text"
    assert stored["provider_sent"] is False
    assert stored["processing_destination"] == "local_parser"
    assert stored["visual_inference"] == "not_run"
    attachment_id = stored["attachment_id"]

    listed = owner.get("/attachments", params={"task_id": "task_lab"}).json()["attachments"]
    assert [item["attachment_id"] for item in listed] == [attachment_id]
    other_task = owner.get("/attachments", params={"task_id": "task_other"}).json()["attachments"]
    assert other_task == []
    foreign = user.get(f"/attachments/{attachment_id}")
    missing = user.get("/attachments/att_missing")
    assert foreign.status_code == 404
    assert missing.status_code == 404
    assert foreign.json()["detail"] == missing.json()["detail"]

    cancelled = owner.post(f"/attachments/{attachment_id}/cancel").json()
    assert cancelled["status"] == "cancelled"
    assert cancelled["extracted_text"] == ""
    preview = owner.get(f"/attachments/{attachment_id}").json()
    assert "12 mL" not in preview["extracted_text"]

    removed = owner.delete(f"/attachments/{attachment_id}")
    assert removed.status_code == 200
    assert owner.get(f"/attachments/{attachment_id}").status_code == 404


def test_pdf_image_and_audio_do_not_invent_content(clients):
    owner, _user = clients
    pdf = _store(
        owner,
        filename="lab.pdf",
        content_type="application/pdf",
        content_base64=base64.b64encode(MINIMAL_PDF).decode("ascii"),
        task_id="task_pdf",
    ).json()
    assert "12 mL" in pdf["extracted_text"]
    assert pdf["pages"][0]["locator"] == "page_1"
    assert pdf["source_kind"] == "extracted_document_text"
    assert pdf["model_inferred_details"] is None

    image = _store(
        owner,
        filename="photo.png",
        content_type="image/png",
        content_base64=base64.b64encode(
            b"\x89PNG\r\n\x1a\n"
            b"\x00\x00\x00\rIHDR"
            b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00"
            b"\x90wS\xde"
        ).decode("ascii"),
        task_id="task_image",
    ).json()
    assert image["extracted_text"] == ""
    assert image["visual_inference"] == "not_run"
    assert "No visual description was generated" in image["missing_content"]
    assert "12 mL" not in str(image)

    denied = _store(
        owner,
        filename="clip.wav",
        content_type="audio/wav",
        content_base64=base64.b64encode(_wav()).decode("ascii"),
        task_id="task_audio",
        consent=False,
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "audio_consent_required"
    audio = _store(
        owner,
        filename="clip.wav",
        content_type="audio/wav",
        content_base64=base64.b64encode(_wav()).decode("ascii"),
        task_id="task_audio",
        consent=True,
    ).json()
    assert audio["transcript_status"] == "unavailable"
    assert audio["transcript"] == ""
    assert "no transcript was produced" in audio["read_note"]

    cancelled_upload = owner.post(
        "/attachments",
        json={
            "filename": "skip.txt",
            "content_type": "text/plain",
            "content_base64": base64.b64encode(b"should not store").decode("ascii"),
            "task_id": "task_cancel",
            "cancel": True,
        },
    ).json()
    assert cancelled_upload["stored"] is False
    assert owner.get("/attachments", params={"task_id": "task_cancel"}).json()["attachments"] == []
