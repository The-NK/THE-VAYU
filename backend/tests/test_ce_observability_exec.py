"""Backend request, task, and provider correlation without secret leakage."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "b" * 36
USER_B_KEY = "c" * 36
SECRET = "sk-observability-secret-4411"


def _make(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    return cfg, TestClient(create_app(cfg))


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce135_command_audit_and_route_share_the_request_id(tmp_path, monkeypatch):
    _cfg, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    request_id = "req_ce135_lifecycle"
    planned = client.post(
        "/commands",
        headers={**owner, "X-Request-ID": request_id},
        json={"text": "Plan a short outline", "mode": "plan"},
    )
    assert planned.status_code == 200, planned.text
    assert planned.headers["x-request-id"] == request_id
    task_id = planned.json()["task_id"]
    assert planned.json()["context_snapshot"]["request_id"] == request_id
    fetched = client.get(f"/tasks/{task_id}", headers=owner)
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["context_snapshot"]["request_id"] == request_id
    audit = client.get("/audit", headers=owner).json()
    matched = [
        entry
        for entry in audit
        if entry.get("metadata", {}).get("request_id") == request_id
        and entry.get("metadata", {}).get("task_id") == task_id
    ]
    assert len(matched) == 1
    assert matched[0]["action_type"] == "command.lifecycle"
    routed = client.post(
        "/providers/route",
        headers={**owner, "X-Request-ID": request_id},
        json={"text": "Plan a short outline"},
    )
    assert routed.status_code == 200, routed.text
    assert routed.json()["request_id"] == request_id
    assert routed.headers["x-request-id"] == request_id
    blob = planned.text + fetched.text + str(audit) + routed.text
    assert SECRET not in blob
    assert OWNER_KEY not in blob
    other = _pair(client, USER_B_KEY)
    hidden = client.get(f"/tasks/{task_id}", headers=other)
    assert hidden.status_code == 404
    other_audit = client.get("/audit", headers=other).json()
    assert all(entry.get("metadata", {}).get("task_id") != task_id for entry in other_audit)


def test_ce135_rejected_secret_is_absent_from_audit_and_diagnostics(tmp_path, monkeypatch):
    _cfg, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    refused = client.post(
        "/commands",
        headers={**owner, "X-Request-ID": "req_ce135_secret"},
        json={"text": f"Store this key {SECRET}", "mode": "plan"},
    )
    assert refused.status_code == 422
    audit = client.get("/audit", headers=owner)
    diag = client.get("/diagnostics", headers=owner)
    assert SECRET not in audit.text
    assert SECRET not in diag.text
    assert SECRET not in refused.text
    disk = []
    for path in tmp_path.rglob("*"):
        if path.is_file() and SECRET.encode() in path.read_bytes():
            disk.append(path.name)
    assert disk == []
