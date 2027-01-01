"""Speech scope, transcript review, and redacted decoder failure checks."""

from __future__ import annotations

import io
import json
import wave

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.voice import local_speech, tinyasr

OWNER_KEY = "S" * 36
USER_KEY = "T" * 36
SENSITIVE = "private phrase vault-open-sesame"


def _recording() -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", ""))
        audio.writeframes(b"\x00\x00" * 800)
    return out.getvalue()


def _client(tmp_path, monkeypatch) -> TestClient:
    folder = tmp_path / "speech"
    folder.mkdir()
    for name in (local_speech._LIBRARY, tinyasr.VAD, "hi-mr-ur.tzf.gz"):
        (folder / name).write_bytes(b"x")
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        speech_dir=folder,
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    client.patch("/permissions/voice.microphone", json={"granted": True})
    return client


def test_exec128_cloud_speech_uses_only_the_approved_scope(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    initial = client.get("/voice/speech-scope").json()
    assert initial["provider"] == "local"
    assert initial["cloud_speech_authorized"] is False
    denied = client.post("/voice/cloud-transcribe", content=_recording())
    assert denied.status_code == 403
    assert denied.json()["detail"] == "cloud_speech_consent_required"
    refused = client.post(
        "/voice/speech-scope",
        json={"selection": "cloud_speech", "consent": False, "approved_scope": "cloud_speech"},
    )
    assert refused.status_code == 403
    selected = client.post(
        "/voice/speech-scope",
        json={"selection": "cloud_speech", "consent": True, "approved_scope": "cloud_speech"},
    )
    assert selected.status_code == 200, selected.text
    body = selected.json()
    assert body["provider"] == "cloud_speech"
    assert body["consent"] is True
    assert body["approved_scope"] == "cloud_speech"
    assert body["cloud_speech_available"] is False
    assert body["uploaded"] is False
    blocked = client.post("/voice/cloud-transcribe", content=_recording()).json()
    assert blocked["status"] == "cloud_speech_unavailable"
    assert blocked["uploaded"] is False
    assert blocked["raw_audio_uploaded"] is False
    audit = json.dumps(client.get("/audit").json())
    assert "cloud_speech" in audit
    assert "RIFF" not in audit
    other = TestClient(client.app)
    other_token = other.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    other.headers["Authorization"] = f"Bearer {other_token}"
    isolated = other.get("/voice/speech-scope").json()
    assert isolated["provider"] == "local"
    assert isolated["cloud_speech_authorized"] is False


def test_exec127_local_transcribe_without_cloud_consent_uploads_no_audio(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    def run(*args, **options):
        del args, options
        return "local draft"

    monkeypatch.setattr(local_speech.LocalSpeech, "transcribe", run)
    scope = client.get("/voice/speech-scope").json()
    assert scope["cloud_speech_authorized"] is False
    reply = client.post(
        "/voice/transcribe?language=hi",
        content=_recording(),
        headers={"Content-Type": "audio/wav"},
    ).json()
    assert reply["text"] == "local draft"
    assert reply["provider"] == "local"
    assert reply["raw_audio_uploaded"] is False
    assert reply["stored"] is False


def test_exec129_transcript_review_sends_text_and_not_raw_capture(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    review = client.post(
        "/voice/transcript-review",
        json={"text": "Open the calendar", "destination": "cloud_model"},
    ).json()
    assert review["payload_type"] == "text"
    assert review["raw_audio_included"] is False
    assert review["text"] == "Open the calendar"
    assert review["provider_called"] is False
    assert review["submission_preview"] == {"kind": "text", "text": "Open the calendar"}
    assert "audio" not in json.dumps(review["submission_preview"])


def test_exec132_decoder_failure_omits_phrase_and_audio_from_diagnostics(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    def run(*args, **options):
        del args, options
        raise local_speech.SpeechFailed(SENSITIVE)

    monkeypatch.setattr(local_speech.LocalSpeech, "transcribe", run)
    raw = _recording()
    reply = client.post(
        "/voice/transcribe?language=hi",
        content=raw,
        headers={"Content-Type": "audio/wav"},
    )
    assert reply.status_code == 502
    assert SENSITIVE not in reply.text
    diagnostics = json.dumps(client.get("/diagnostics").json())
    audit = json.dumps(client.get("/audit").json())
    blob = diagnostics + audit + reply.text
    assert SENSITIVE not in blob
    assert "vault-open-sesame" not in blob
    assert raw[:8].hex() not in blob
