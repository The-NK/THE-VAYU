"""Model routing, context limits, tool schema, and owner override checks."""

from __future__ import annotations

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "U" * 36


def _app(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return app, client


def _client(tmp_path, monkeypatch) -> TestClient:
    return _app(tmp_path, monkeypatch)[1]


def _enable_cloud(client: TestClient) -> None:
    for provider, secret, model in (
        ("openai", "sk-route-openai-0001", "gpt-4o-mini"),
        ("gemini", "gm-route-gemini-0001", "gemini-2.5-flash"),
    ):
        added = client.post(
            "/owner/credentials",
            json={"provider": provider, "label": provider, "secret_value": secret, "models": [model]},
        )
        assert added.status_code == 200, added.text
        enabled = client.patch(f"/owner/catalog/{model}", json={"enabled": True})
        assert enabled.status_code == 200, enabled.text


def test_exec031_factual_route_stays_within_budget(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _enable_cloud(client)
    ready = [
        row["model_id"]
        for row in client.get("/models").json()
        if row.get("available")
    ]
    assert "vayu-local-rules-v1" in ready
    assert "gpt-4o-mini" in ready
    routed = client.post("/providers/route", json={"text": "What is the capital of France?"})
    assert routed.status_code == 200, routed.text
    body = routed.json()
    assert body["workflow"] == "answer"
    assert body["model_id"] == "vayu-local-rules-v1"
    usage = client.get("/owner/usage").json()
    assert usage["budget"]["paid_fallback_authorized"] is False
    assert usage["estimated_spend_usd"] == 0
    assert usage["request_count"] == 0


def test_exec032_long_input_is_not_silently_truncated(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    text = "word " * 14000
    routed = client.post("/providers/route", json={"text": text})
    assert routed.status_code == 200, routed.text
    body = routed.json()
    assert body["truncated"] is False
    assert body["text"] == text
    assert body["model"]["error"] == "context_limit_exceeded"
    assert body["model"]["estimated_tokens"] > body["model"]["context_limit"]
    assert body["model"]["chunks_required"] >= 2

    _enable_cloud(client)
    wider = client.post("/providers/route", json={"text": text}).json()
    assert wider["text"] == text
    assert wider["model_id"] == "gpt-4o-mini"
    assert wider["model"]["reason"] == "selected_model_with_larger_context"
    assert wider["model"]["estimated_tokens"] <= wider["model"]["context_limit"]


def test_exec033_vision_request_reports_unavailable_for_text_runtime(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    routed = client.post(
        "/providers/route",
        json={"text": "describe the attached image", "require_vision": True},
    ).json()
    assert routed["model"]["error"] == "no_vision_model_configured"
    assert routed["model"]["selected"] is None
    assert routed["unsupported_call"] is False


def test_exec034_tool_route_uses_only_the_tested_schema(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    routed = client.post(
        "/providers/route",
        json={"text": "calculate 6 * 7", "require_tools": True},
    ).json()
    assert routed["model_id"] == "vayu-local-rules-v1"
    assert routed["model"]["schema_support"] == "local_calculator"
    answered = client.post("/commands", json={"text": "calculate 6 * 7", "mode": "ask"}).json()
    assert answered["status"] == "completed"
    assert "42" in answered["summary"]
    rejected = client.post("/commands", json={"text": "calculate 6 *", "mode": "ask"}).json()
    assert rejected["status"] == "failed"
    assert "42" not in rejected.get("summary", "")


def test_exec035_owner_preference_is_honored_when_the_model_is_ready(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _enable_cloud(client)
    chosen = client.patch("/owner/models/active", json={"model_id": "vayu-local-rules-v1"})
    assert chosen.status_code == 200, chosen.text
    routed = client.post("/providers/route", json={"text": "Name one primary color."}).json()
    assert routed["model_id"] == "vayu-local-rules-v1"
    paid = client.patch("/owner/models/active", json={"model_id": "gpt-4o-mini"})
    assert paid.status_code == 200, paid.text
    limited = client.patch("/owner/budget", json={"per_task_limit_usd": 0.000001, "hard_stop": True})
    assert limited.status_code == 200, limited.text
    blocked = client.post("/providers/route", json={"text": "Name one primary color."}).json()
    assert blocked["model"]["error"] == "budget_limit_exceeded"
    assert blocked["model_id"] is None


def test_exec036_text_only_override_conflicts_with_vision(tmp_path, monkeypatch):
    app, client = _app(tmp_path, monkeypatch)
    _enable_cloud(client)
    vision = app.state.vayu.providers.catalog["gpt-4o-mini"]
    vision.capability_verification = "verified"
    active = client.patch("/owner/models/active", json={"model_id": "vayu-local-rules-v1"})
    assert active.status_code == 200, active.text
    routed = client.post(
        "/providers/route",
        json={"text": "describe the image", "require_vision": True},
    ).json()
    assert routed["model"]["error"] == "owner_model_lacks_modality"
    assert "No vision call was made" in routed["model"]["message"]
    assert routed.get("model_id") in {None, ""}
    assert routed["unsupported_call"] is False
    assert client.get("/owner/usage").json()["request_count"] == 0
