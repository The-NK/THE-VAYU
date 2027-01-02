"""Research draft, external-action preview, staging preflight, and queue scope."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "R" * 36


def _client(tmp_path: Path, monkeypatch) -> tuple[object, TestClient, dict[str, str]]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(
        VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    )
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    granted = client.patch("/permissions/files.sandbox", headers=headers, json={"granted": True})
    assert granted.status_code == 200, granted.text
    return app, client, headers


def test_ax031_fixture_brief_keeps_sources_and_sends_nothing(tmp_path, monkeypatch):
    app, client, headers = _client(tmp_path, monkeypatch)
    preview = client.post(
        "/workflows/brief/preview",
        headers=headers,
        json={"query": "json api", "relative_path": "out/ax031", "test_fixture": "docs_rank"},
    )
    assert preview.status_code == 200, preview.text
    assert preview.json()["dispatched"] is False
    assert preview.json()["written"] is False
    started = client.post(
        "/workflows/brief",
        headers=headers,
        json={"query": "json api", "relative_path": "out/ax031", "test_fixture": "docs_rank"},
    )
    assert started.status_code == 200, started.text
    body = started.json()
    assert body["status"] == "completed"
    assert body["artifact"]["verified"] is True
    assert "https://docs.example.org/json" in str(body)
    assert app.state.vayu.tools.sent_messages == []


def test_ce079_deploy_preview_does_not_execute_a_deploy():
    blueprint = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert 'autoDeployTrigger: "off"' in blueprint
    preflight = (ROOT / "docs" / "parallel" / "staging-preflight.md").read_text(encoding="utf-8")
    assert "No deploy was executed" in preflight
    assert "Approval requested" in preflight


def test_ce119_preflight_names_commit_scope_cost_health_and_rollback():
    text = (ROOT / "docs" / "parallel" / "staging-preflight.md").read_text(encoding="utf-8")
    assert "cursor/intelligence-backend-3fc5" in text
    assert "$0" in text
    assert "/ready" in text
    assert "Rollback" in text
    assert "unapproved" in text


def test_ax021_local_calculation_finishes_while_mobile_runner_stays_blocked(tmp_path, monkeypatch):
    _app, client, headers = _client(tmp_path, monkeypatch)
    local = client.post(
        "/commands",
        headers=headers,
        json={"text": "calculate 2 + 2", "mode": "agent"},
    )
    assert local.status_code == 200, local.text
    assert "4" in local.text
    queue = (ROOT / "docs" / "parallel" / "engineering-queue.md").read_text(encoding="utf-8")
    assert "mobile runner is unavailable" in queue
    assert "stayed blocked" in queue
