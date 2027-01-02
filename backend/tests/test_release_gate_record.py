"""Independent release gates stay separate and release stays pending."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "G" * 36


def test_release_gates_stay_independent_and_pending(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    gates = (ROOT / "docs/parallel/release-gates.md").read_text(encoding="utf-8")
    for heading in (
        "## Correctness",
        "## Security",
        "## Privacy",
        "## Usability",
        "## Accessibility",
        "## Performance",
    ):
        assert heading in gates
    assert "Passing one gate does not pass another." in gates
    assert "Release stays NOT READY." in gates
    assert "windows-server-2022-vm" in gates
    assert "test_release_ledger_keeps_commit_environment_and_evidence_class" in gates
    assert "Marketing ratings are not used." in gates

    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    caps = client.get("/capabilities", headers={"Authorization": f"Bearer {token}"}).json()
    assert caps["omnipotent"] is False
    assert caps["production_verified"] is False
    flags = caps.get("feature_flags") or {}
    assert flags.get("live_provider") is False
    assert flags.get("coding_execute") is False
    assert flags.get("messaging_send") is False
