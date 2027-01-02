"""Typed preview checks for routing and repository hygiene."""

from __future__ import annotations

import subprocess
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "P" * 36
USER_KEY = "Q" * 36
ROOT = Path(__file__).resolve().parents[2]


def _client(tmp_path: Path, monkeypatch) -> tuple[TestClient, dict[str, str], dict[str, str]]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    client = TestClient(
        create_app(
            VayuConfig(
                data_dir=tmp_path / "data",
                encryption_key=Fernet.generate_key().decode("ascii"),
            )
        )
    )
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    other = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    }
    return client, owner, other


def test_wq354_route_preview_does_not_exercise_or_spend(tmp_path, monkeypatch):
    client, owner, _other = _client(tmp_path, monkeypatch)
    before = client.get("/owner/usage", headers=owner).json()
    fast = client.post(
        "/providers/route/preview",
        headers=owner,
        json={"text": "Name one primary color."},
    )
    tools = client.post(
        "/providers/route/preview",
        headers=owner,
        json={"text": "calculate 6 * 7", "require_tools": True},
    )
    reasoning = client.post(
        "/providers/route/preview",
        headers=owner,
        json={"text": "Prove the concurrency theorem and review the code."},
    )
    assert fast.status_code == 200, fast.text
    assert tools.status_code == 200, tools.text
    assert reasoning.status_code == 200, reasoning.text
    for response in (fast, tools, reasoning):
        body = response.json()
        assert body["preview"] is True
        assert body["dispatched"] is False
        assert body["exercised"] is False
        assert body["paid_called"] is False
        assert "not exercised" in body["explanation"]
    assert fast.json()["proposed"]["model_id"] == "vayu-local-rules-v1"
    assert tools.json()["proposed"]["tool_chain"] == ["calculator"]
    assert reasoning.json()["proposed"]["model_id"] is None
    assert reasoning.json()["proposed"]["model"]["error"] == "no_critical_model"
    after = client.get("/owner/usage", headers=owner).json()
    assert after["estimated_spend_usd"] == before["estimated_spend_usd"] == 0
    assert after["request_count"] == before["request_count"] == 0
    routed = client.post(
        "/providers/route",
        headers=owner,
        json={"text": "Name one primary color."},
    )
    assert routed.status_code == 200, routed.text
    assert routed.json()["model_id"] == "vayu-local-rules-v1"
    assert "preview" not in routed.json()


def test_wq498_hygiene_preview_records_scope_without_a_clean_history_claim(tmp_path, monkeypatch):
    client, owner, other = _client(tmp_path, monkeypatch)
    before = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    denied = client.post("/owner/hygiene/preview", headers=other)
    assert denied.status_code == 403
    preview = client.post("/owner/hygiene/preview", headers=owner)
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["preview"] is True
    assert body["dispatched"] is False
    assert body["mutated"] is False
    assert body["all_history_certified"] is False
    assert body["secrets_absent_claim"] is False
    assert "tracked working tree" in body["scope"]
    assert "pending diff" in body["scope"]
    assert "does not claim that no secret is exposed" in body["explanation"]
    after = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert after == before
