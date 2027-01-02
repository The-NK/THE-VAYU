"""Provider fixture normalization, endpoint rejection, rotation, and vision routing."""

from __future__ import annotations

import socket

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.router import normalize_anthropic_message

OWNER_KEY = "T" * 36
SECRET = "sk-provider-exec-9900"


def _client(tmp_path, monkeypatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def test_exec026_anthropic_fixture_keeps_text_and_usage():
    parsed = normalize_anthropic_message(
        {
            "type": "message",
            "content": [{"type": "text", "text": "Fixture reply"}],
            "usage": {"input_tokens": 11, "output_tokens": 4},
        }
    )
    assert parsed["text"] == "Fixture reply"
    assert parsed["input_tokens"] == 11
    assert parsed["output_tokens"] == 4
    assert parsed["live_call"] is False


def test_exec027_and_028_unsafe_endpoints_send_no_secret(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    opened: list[str] = []

    def guarded(address, *args, **kwargs):
        opened.append(str(address))
        raise AssertionError(f"outbound connection {address}")

    monkeypatch.setattr(socket, "create_connection", guarded)
    blocked = client.post(
        "/owner/credentials",
        json={
            "provider": "openai",
            "label": "custom",
            "secret_value": SECRET,
            "endpoint": "https://127.0.0.1/v1",
        },
    )
    assert blocked.status_code == 422
    assert blocked.json()["detail"] == "private_endpoint_blocked"
    assert SECRET not in blocked.text
    insecure = client.post(
        "/owner/credentials",
        json={
            "provider": "openai",
            "label": "insecure",
            "secret_value": SECRET,
            "endpoint": "http://api.example.com/v1",
        },
    )
    assert insecure.status_code == 422
    assert SECRET not in insecure.text
    assert opened == []
    listed = client.get("/owner/credentials").json()
    assert listed == [] or listed.get("items") == [] or listed.get("total") == 0


def test_exec029_failed_rotation_keeps_the_previous_credential(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "rotate", "secret_value": SECRET},
    ).json()
    rotated = client.put(
        f"/owner/credentials/{added['credential_id']}",
        json={
            "new_secret_value": "sk-provider-exec-1100",
            "expected_version": added["version"],
        },
    )
    assert rotated.status_code == 200, rotated.text
    assert rotated.json()["rotation_pending"] is True
    failed = client.post(
        f"/owner/credentials/{added['credential_id']}/test",
        json={"simulated_status": 401},
    )
    assert failed.status_code == 200, failed.text
    assert failed.json()["status"] == "rotation_rejected"
    current = client.get(f"/owner/credentials/{added['credential_id']}").json()
    assert current["masked_hint"] == "****9900"
    assert current["rotation_pending"] is False
    assert "sk-provider-exec-1100" not in str(current)


def test_exec030_text_only_runtime_is_excluded_from_vision(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    routed = client.post(
        "/providers/route",
        json={"text": "describe this image", "require_vision": True},
    )
    assert routed.status_code == 200, routed.text
    body = routed.json()
    selected = body["model"].get("selected") or body["model"].get("model_id")
    assert selected in {None, ""}
    assert body["model"].get("error") == "no_vision_model_configured"
    assert "deterministic" not in str(body["model"]).lower() or selected in {None, ""}
