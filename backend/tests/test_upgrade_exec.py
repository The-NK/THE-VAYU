"""Previous settings and model packs survive an upgrade candidate restart."""

from __future__ import annotations

import hashlib

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.voice import local_speech, tinyasr

OWNER_KEY = "U" * 36


def test_exec323_upgrade_preserves_settings_and_model_packs(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    speech = tmp_path / "speech"
    speech.mkdir()
    pack = speech / "en-es-it-pt.tzf.gz"
    pack.write_bytes(b"previous-model-pack")
    (speech / local_speech._LIBRARY).write_bytes(b"library")
    (speech / tinyasr.VAD).write_bytes(b"vad")
    before = hashlib.sha256(pack.read_bytes()).hexdigest()
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        speech_dir=speech,
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    saved = client.post("/memory/preferences", json={"key": "theme", "value": "dark"})
    assert saved.status_code == 200, saved.text
    quiet = client.put(
        "/schedule-preferences",
        json={"quiet_start": "22:00", "quiet_end": "07:00", "timezone": "UTC"},
    )
    assert quiet.status_code == 200, quiet.text
    assert "en" in client.get("/capabilities").json()["speech_languages"]

    upgraded = TestClient(create_app(cfg))
    token2 = upgraded.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    upgraded.headers["Authorization"] = f"Bearer {token2}"
    prefs = upgraded.get("/memory/export").json()["preferences"]
    assert any(item["key"] == "theme" and item["value"] == "dark" for item in prefs)
    restored = upgraded.get("/schedule-preferences").json()
    assert restored["quiet_start"] == "22:00"
    assert restored["quiet_end"] == "07:00"
    assert restored["timezone"] == "UTC"
    assert hashlib.sha256(pack.read_bytes()).hexdigest() == before
    assert "en" in upgraded.get("/capabilities").json()["speech_languages"]
    migrations = upgraded.get("/diagnostics").json()["sqlite_migrations"]
    assert migrations["schema_version"] == 2
    assert migrations["applied_versions"] == [1, 2]
    assert migrations["recovery_strategy"]
