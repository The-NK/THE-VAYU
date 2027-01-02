"""Offline staging isolation, pairing revoke and deployment gates."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "O" * 36
USER_KEY = "U" * 36
FERNET_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}=")


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _pair(client: TestClient, key: str) -> str:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    token = response.json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return token


def test_staging_configuration_stays_vayu_only_and_unapproved():
    compose = _read("staging/compose.yaml")
    plan = _read("staging/PLAN.md")
    render = _read("render.yaml")
    workflow = _read(".github/workflows/ci.yml")
    backend_docker = _read("backend/Dockerfile")
    desktop_docker = _read("desktop/Dockerfile")
    local_compose = _read("docker-compose.yml")
    guide = _read("docs/parallel/secret-setup.md")

    joined = (
        f"{compose}\n{plan}\n{render}\n{workflow}\n{backend_docker}\n"
        f"{desktop_docker}\n{local_compose}\n{guide}"
    )
    assert "srit" not in joined.lower()
    assert "name: vayu-staging" in compose
    assert "VAYU_LLM_PROVIDER: deterministic_local" in compose
    assert "pull_policy: never" in compose
    assert "awaiting owner approval" in plan.lower()
    assert "$0" in plan
    assert "Backup and rollback" in plan
    assert 'autoDeployTrigger: "off"' in render
    assert "healthCheckPath: /health" in render
    assert "sync: false" in render
    assert "vayu_engine.api.app:app" in backend_docker
    assert "${PORT:-$VAYU_PORT}" in backend_docker
    assert "/health" in backend_docker
    assert "nginx" in desktop_docker
    assert "VITE_VAYU_ENGINE_URL" in desktop_docker
    assert "container_name: vayu-backend" in local_compose
    assert "container_name: vayu-desktop-web" in local_compose
    assert "vayu_data:/var/lib/vayu" in local_compose
    assert "${VAYU_PAIRING_KEY:?Set a random pairing key}" in local_compose
    assert "${VAYU_ENCRYPTION_KEY:?Set a Fernet key}" in local_compose
    assert "region: singapore" in render
    assert "plan: free" in render
    assert "free Render blueprint lacks durable storage" in plan

    for name in (
        "VAYU_PAIRING_KEY",
        "VAYU_ENCRYPTION_KEY",
        "VAYU_SECONDARY_KEYS",
        "VAYU_DATA_DIR",
        "VAYU_STAGE_IMAGE",
        "VAYU_STAGE_VOLUME",
        "VAYU_STAGE_IP",
        "VAYU_STAGE_HOST",
    ):
        assert name in guide
    assert FERNET_TOKEN.search(guide) is None
    assert "ghcr.io" in workflow
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "push: ${{ github.event_name == 'push' && github.ref == 'refs/heads/main' }}" in workflow


def test_local_staging_profile_keeps_health_origin_persistence_and_revoke(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    key = Fernet.generate_key().decode("ascii")
    data_dir = tmp_path / "staging-data"
    cfg = VayuConfig(
        data_dir=data_dir,
        encryption_key=key,
        cors_origins=("http://tauri.localhost",),
    )
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    _pair(owner, OWNER_KEY)
    _pair(user, USER_KEY)

    health = owner.get("/health")
    ready = owner.get("/ready")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert ready.status_code == 200
    assert ready.json()["checkpoint_ok"] is True

    denied = owner.get("/health", headers={"Origin": "https://example.invalid"})
    assert denied.status_code == 403

    granted = owner.patch("/permissions/files.sandbox", json={"granted": True})
    assert granted.status_code == 200
    created = owner.post("/notes", json={"title": "Stage", "content": "persist marker"})
    assert created.status_code == 200

    restarted = create_app(VayuConfig(data_dir=data_dir, encryption_key=key, cors_origins=("http://tauri.localhost",)))
    again = TestClient(restarted)
    _pair(again, OWNER_KEY)
    titles = [row["title"] for row in again.get("/notes").json()]
    assert titles == ["Stage"]
    user_again = TestClient(restarted)
    _pair(user_again, USER_KEY)
    assert user_again.get("/notes").json() == []

    revoked = owner.delete("/pairing")
    assert revoked.status_code == 200
    assert revoked.json()["revoked"] is True
    after = owner.get("/notes")
    assert after.status_code == 401
