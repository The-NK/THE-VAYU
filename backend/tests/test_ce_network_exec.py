"""Injected provider network faults with bounded retries and one recovery."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "d" * 36
USER_B_KEY = "e" * 36
FAULTS = {
    "dns": "Provider name lookup failed. No request was sent.",
    "tls": "Provider TLS handshake failed. No request was sent.",
    "disconnect": "Provider connection closed. The task was kept for recovery.",
    "slow": "Provider response exceeded the wait budget. The task was kept for recovery.",
}


def _make(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    return TestClient(create_app(cfg))


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce132_network_faults_stay_bounded_and_recover_once(tmp_path, monkeypatch):
    client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    for fault, message in FAULTS.items():
        planned = client.post(
            "/commands",
            headers=owner,
            json={"text": "Plan a two step outline", "mode": "plan"},
        )
        assert planned.status_code == 200, planned.text
        task_id = planned.json()["task_id"]
        assert len(planned.json()["steps"]) >= 1
        result = client.post(
            "/providers/network-fault",
            headers=owner,
            json={
                "fault": fault,
                "task_id": task_id,
                "partial": f"partial {fault}",
                "expression": "2 + 2",
            },
        )
        assert result.status_code == 200, result.text
        body = result.json()
        assert body["message"] == message
        assert body["attempts"] <= body["attempt_cap"] == 2
        assert body["paid_called"] is False
        assert body["network_called"] is False
        assert body["result"] == "4"
        assert body["stage"] == "interrupted"
        assert body["recovered_partial"] == f"partial {fault}"
        assert body["recovery_applied"] == 1
        assert body["duplicate_side_effect"] is False
        kept = client.get(f"/tasks/{task_id}", headers=owner)
        assert kept.status_code == 200, kept.text
        hidden = client.post(
            "/providers/network-fault",
            headers=_pair(client, USER_B_KEY),
            json={"fault": fault, "task_id": task_id, "partial": "other", "expression": "2 + 2"},
        )
        assert hidden.status_code == 404
