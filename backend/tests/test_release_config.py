"""Release configuration stays isolated, gated and documented."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "R" * 36
ARTIFACTS = (
    "render.yaml",
    "backend/Dockerfile",
    "desktop/Dockerfile",
    "docker-compose.yml",
    "staging/compose.yaml",
    ".github/workflows/ci.yml",
)


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_release_configuration_stays_isolated_and_gated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    files = {name: _read(name) for name in ARTIFACTS}
    joined = "\n".join(files.values()).lower()
    assert "srit" not in joined
    render = files["render.yaml"]
    assert "name: vayu-engine" in render
    assert 'autoDeployTrigger: "off"' in render
    assert "dockerfilePath: ./backend/Dockerfile" in render
    assert "sync: false" in render
    assert "VAYU_PAIRING_KEY" in render
    workflow = files[".github/workflows/ci.yml"]
    assert "secrets.GITHUB_TOKEN" in workflow
    assert "VAYU_PAIRING_KEY=\"$(python -c 'import secrets;print(secrets.token_urlsafe())')\"" in workflow
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "${{ github.sha }}" in workflow
    assert "push: ${{ github.event_name == 'push' && github.ref == 'refs/heads/main' }}" in workflow
    client = _read("desktop/src/api/client.ts")
    assert "VITE_VAYU_ENGINE_URL" in client
    assert "http://127.0.0.1:8420" in client
    deployment = _read("docs/deployment.md")
    assert "cold start" in deployment
    assert "do NOT rely on recurring schedules while sleeping" in deployment
    assert "Never deploy" in deployment
    handoff = _read("HANDOFF.md")
    assert "NOT READY" in handoff
    assert "Nothing was merged and nothing was deployed" in handoff

    recorded = _read("docs/parallel/release-artifacts.md")
    assert "Release decision: NOT READY" in recorded
    assert "Build version: 0.4.0" in recorded
    for name in ARTIFACTS:
        digest = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        assert f"{name}: {digest}" in recorded

    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        cors_origins=("http://tauri.localhost",),
    )
    app = create_app(cfg)
    client_http = TestClient(app)
    token = client_http.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client_http.headers["Authorization"] = f"Bearer {token}"
    allowed = client_http.get("/health", headers={"Origin": "http://tauri.localhost"})
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "http://tauri.localhost"
    denied = client_http.get("/health", headers={"Origin": "https://example.invalid"})
    assert denied.status_code == 403
    version = client_http.get("/diagnostics").json()["version"]
    assert version == "0.4.0"
