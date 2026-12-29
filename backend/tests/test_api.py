"""FastAPI endpoint integration tests using Starlette/FastAPI TestClient."""

from pathlib import Path

from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig


def test_api_end_to_end_flows(tmp_path: Path) -> None:
    app = create_app(VayuConfig.from_env(data_dir_override=tmp_path))
    client = TestClient(app)

    assert client.get("/health").status_code == 200

    # Submit blocked banking request
    blocked_resp = client.post(
        "/commands",
        json={"text": "Open Coinbase and buy Bitcoin", "device": "android"},
    )
    assert blocked_resp.status_code == 200
    assert blocked_resp.json()["status"] == "blocked"

    # Submit message command -> confirm on desktop -> check security & audit
    msg_resp = client.post(
        "/commands",
        json={
            "text": "Send message to Maya on Slack saying Review is ready",
            "device": "android",
        },
    )
    assert msg_resp.status_code == 200
    task_id = msg_resp.json()["task_id"]
    assert msg_resp.json()["status"] == "awaiting_confirmation"

    confirm_resp = client.post(
        f"/tasks/{task_id}/confirm",
        json={"approved": True, "device": "desktop"},
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["status"] == "completed"

    sec = client.get("/security/status").json()
    assert sec["sandbox_active"] is True
    assert sec["blocked_attempts_logged"] >= 1

    audit_entries = client.get("/audit").json()
    assert len(audit_entries) >= 2
