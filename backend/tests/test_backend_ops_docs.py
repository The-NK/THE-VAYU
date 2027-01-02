"""Backend operations guide matches health checks, troubleshooting and evidence records."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "B" * 36
SHA = re.compile(r"Tested source SHA: `([0-9a-f]{40})`")


def test_backend_ops_guide_matches_health_and_evidence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    guide = (ROOT / "docs/parallel/backend-ops.md").read_text(encoding="utf-8")
    progress = (ROOT / "docs/parallel/intelligence-progress.md").read_text(encoding="utf-8")
    artifacts = (ROOT / "docs/parallel/release-artifacts.md").read_text(encoding="utf-8")
    assert "GET /health" in guide
    assert "GET /ready" in guide
    assert "VAYU_ENCRYPTION_KEY" in guide
    assert "autoDeployTrigger" in guide
    assert "quota exhausted" in guide
    assert "checkpoint_recovery_required" in guide
    assert "PC control stays unavailable" in guide
    assert "python -m pytest -q" in guide
    assert "intelligence-progress.md" in guide
    assert "python -m pytest -q" in progress
    match = SHA.search(progress)
    assert match is not None
    assert "Release decision: NOT READY" in artifacts
    assert "sk-" not in artifacts
    assert "OWNER_KEY" not in guide

    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        cors_origins=("http://tauri.localhost",),
    )
    client = TestClient(create_app(cfg))
    health = client.get("/health")
    ready = client.get("/ready")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["version"] == "0.4.0"
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    diag = client.get("/diagnostics", headers={"Authorization": f"Bearer {token}"})
    assert diag.status_code == 200
    assert diag.json()["secrets_exposed"] is False
    denied = client.get("/health", headers={"Origin": "https://example.invalid"})
    assert denied.status_code == 403
