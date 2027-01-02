"""Stop and resume checks for reasoning review and repository hygiene."""

from __future__ import annotations

import subprocess
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "V" * 36
USER_KEY = "W" * 36


def _client(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, TestClient, dict[str, str], dict[str, str]]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    other = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    }
    return cfg, client, owner, other


def test_wq357_stop_between_reasoning_and_review_blocks_the_review(tmp_path, monkeypatch):
    _cfg, client, owner, other = _client(tmp_path, monkeypatch)
    reasoned = client.post(
        "/providers/reason",
        headers=owner,
        json={
            "task_id": "reason-1",
            "text": "Local reasoning note",
            "dependencies": ["route-local"],
        },
    )
    assert reasoned.status_code == 200, reasoned.text
    assert reasoned.json()["status"] == "reasoned"
    assert reasoned.json()["review_pending"] is True
    assert reasoned.json()["paid_called"] is False
    stopped = client.post("/providers/reason/reason-1/stop", headers=owner)
    assert stopped.status_code == 200, stopped.text
    assert stopped.json()["reasoning_completed"] is True
    assert stopped.json()["review_applied"] is False
    blocked = client.post("/providers/reason/reason-1/review", headers=owner)
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "reason_review_stopped"
    hidden = client.post("/providers/reason/reason-1/stop", headers=other)
    assert hidden.status_code == 404
    usage = client.get("/owner/usage", headers=owner).json()
    assert usage["request_count"] == 0
    assert usage["estimated_spend_usd"] == 0


def test_wq358_resume_reuses_reasoning_and_reviews_once(tmp_path, monkeypatch):
    cfg, client, owner, _other = _client(tmp_path, monkeypatch)
    client.post(
        "/providers/reason",
        headers=owner,
        json={
            "task_id": "reason-2",
            "text": "Local reasoning note",
            "dependencies": ["route-local"],
        },
    )
    client.post("/providers/reason/reason-2/stop", headers=owner)
    restarted = TestClient(create_app(cfg))
    token = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    changed = restarted.post(
        "/providers/reason/reason-2/resume",
        headers=headers,
        json={"dependencies": ["route-changed"]},
    )
    assert changed.status_code == 409
    assert changed.json()["detail"] == "reason_dependencies_changed"
    resumed = restarted.post(
        "/providers/reason/reason-2/resume",
        headers=headers,
        json={"dependencies": ["route-local"]},
    )
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["reused"] is True
    assert resumed.json()["reasoning_count"] == 1
    assert resumed.json()["review_applied"] is True
    assert resumed.json()["paid_called"] is False
    again = restarted.post("/providers/reason/reason-2/review", headers=headers)
    assert again.json()["duplicate"] is True
    other_token = restarted.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    hidden = restarted.post(
        "/providers/reason/reason-2/resume",
        headers={"Authorization": f"Bearer {other_token}"},
        json={"dependencies": ["route-local"]},
    )
    assert hidden.status_code == 404


def test_wq501_wq502_stop_before_history_rewrite_and_resume_with_owner_review(tmp_path, monkeypatch):
    _cfg, client, owner, other = _client(tmp_path, monkeypatch)
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "hygiene@example.test"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "hygiene"], cwd=repo, check=True, capture_output=True)
    (repo / "notes.txt").write_text("synthetic note\n", encoding="utf-8")
    subprocess.run(["git", "add", "notes.txt"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "add note"], cwd=repo, check=True, capture_output=True)
    before = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    denied = client.post("/owner/hygiene/plan", headers=other, json={"finding_path": "notes.txt"})
    assert denied.status_code == 403
    planned = client.post("/owner/hygiene/plan", headers=owner, json={"finding_path": "notes.txt"})
    assert planned.status_code == 200, planned.text
    plan_id = planned.json()["plan_id"]
    assert planned.json()["rewrite_started"] is False
    stopped = client.post(f"/owner/hygiene/plan/{plan_id}/stop", headers=owner)
    assert stopped.status_code == 200, stopped.text
    assert stopped.json()["status"] == "stopped"
    assert stopped.json()["rewrite_started"] is False
    assert stopped.json()["force_push"] is False
    rewrite = client.post("/owner/hygiene/rewrite", headers=owner)
    assert rewrite.status_code == 403
    assert rewrite.json()["detail"] == "history_rewrite_not_authorized"
    resumed = client.post(f"/owner/hygiene/plan/{plan_id}/resume", headers=owner)
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["status"] == "owner_review"
    assert resumed.json()["owner_review_required"] is True
    assert resumed.json()["force_push"] is False
    assert resumed.json()["rewrite_started"] is False
    after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    assert after == before
