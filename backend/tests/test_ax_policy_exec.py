"""Provider configuration, spend scope, draft delivery, and media receipts."""

from __future__ import annotations

import base64
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "P" * 36
USER_KEY = "Q" * 36


def _make(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    )
    return app, TestClient(app)


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce026_nvidia_adapter_uses_the_official_host_and_no_hardcoded_key():
    source = (ROOT / "backend" / "vayu_engine" / "providers" / "nvidia.py").read_text(encoding="utf-8")
    assert 'HTTPSConnection("integrate.api.nvidia.com"' in source
    assert "nvapi-" not in source
    assert "base_url" not in source


def test_ax024_zero_spend_blocks_paid_dispatch_and_keeps_the_local_task(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "openai",
            "label": "paid",
            "secret_value": "sk-budget-openai-1100",
            "models": ["gpt-4o-mini"],
        },
    )
    assert added.status_code == 200, added.text
    limited = client.patch(
        "/owner/budget",
        headers=owner,
        json={"daily_limit_usd": 0, "hard_stop": True},
    )
    assert limited.status_code == 200, limited.text
    denied = client.post(
        "/providers/paid-dispatch",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    )
    assert denied.status_code == 200, denied.text
    assert denied.json()["paid_called"] is False
    assert denied.json()["denied"] is True
    local = client.post(
        "/commands",
        headers=owner,
        json={"text": "calculate 2 + 2", "mode": "agent"},
    )
    assert local.status_code == 200, local.text
    assert "4" in local.text
    usage = client.get("/owner/usage", headers=owner).json()
    assert usage["request_count"] == 0
    assert usage["estimated_spend_usd"] == 0


def test_ax032_draft_reload_keeps_the_delivery_counter_at_zero(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    headers = _pair(client, USER_KEY)
    granted = client.patch(
        "/permissions/apps.messaging",
        headers=owner,
        json={"granted": True, "account_id": "user_b"},
    )
    assert granted.status_code == 200, granted.text
    created = client.post(
        "/memory/contacts",
        headers=headers,
        json={"name": "Ravi Shah", "preferred_channel": "slack", "handle": "ravi.shah"},
    )
    assert created.status_code == 200, created.text
    draft = client.post(
        "/commands",
        headers=headers,
        json={"text": "Send a message to Ravi Shah on Slack saying hello", "mode": "plan"},
    )
    assert draft.status_code == 200, draft.text
    task_id = draft.json()["task_id"]
    reopened = client.get(f"/tasks/{task_id}", headers=headers)
    assert reopened.status_code == 200, reopened.text
    assert app.state.vayu.tools.sent_messages == []
    assert "Nothing sent" in reopened.text or reopened.json()["status"] != "completed"


def test_ax033_changed_recipient_rejects_the_original_confirmation(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    headers = _pair(client, USER_KEY)
    granted = client.patch(
        "/permissions/apps.messaging",
        headers=owner,
        json={"granted": True, "account_id": "user_b"},
    )
    assert granted.status_code == 200, granted.text
    for name, handle in (("Ravi Shah", "ravi.shah"), ("Ravi Sharma", "ravi.sharma")):
        created = client.post(
            "/memory/contacts",
            headers=headers,
            json={"name": name, "preferred_channel": "slack", "handle": handle},
        )
        assert created.status_code == 200, created.text
    draft = client.post(
        "/commands",
        headers=headers,
        json={"text": "Send a message to Ravi Shah on Slack saying hello", "mode": "agent"},
    ).json()
    edited = client.patch(
        f"/tasks/{draft['task_id']}/plan",
        headers=headers,
        json={"step_index": 0, "recipient": "Ravi Sharma", "device": "desktop"},
    )
    assert edited.status_code == 200, edited.text
    stale = client.post(
        f"/tasks/{draft['task_id']}/confirm",
        headers=headers,
        json={
            "approved": True,
            "approval_id": draft["approval_id"],
            "plan_version": draft["plan_version"],
            "approval_digest": draft["approval_digest"],
        },
    )
    assert stale.status_code == 409
    assert app.state.vayu.tools.sent_messages == []


def test_ce064_pdf_reading_order_matches_headings_and_names_the_image_limit(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    granted = client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    assert granted.status_code == 200, granted.text
    exported = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "pdf",
            "relative_path": "out/ce064",
            "title": "Order",
            "sections": [
                {"heading": "First", "body": "Alpha"},
                {"heading": "Second", "body": "Beta"},
            ],
        },
    )
    assert exported.status_code == 200, exported.text
    body = exported.json()
    assert body["reading_order"] == ["First", "Second"]
    checklist = (ROOT / "docs" / "parallel" / "accessibility-checklist.md").read_text(encoding="utf-8")
    assert "image alternative" in checklist
    assert "limitation" in checklist
    path = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir / body["path"]
    text = path.read_bytes()
    assert text.startswith(b"%PDF")


def test_ce075_video_input_returns_a_receipt_without_a_provider_call(tmp_path, monkeypatch):
    _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    stored = client.post(
        "/attachments",
        headers=owner,
        json={
            "filename": "clip.mp4",
            "content_type": "video/mp4",
            "content_base64": base64.b64encode(b"\x00\x00\x00\x18ftypmp42").decode(),
            "task_id": "task_ce075",
            "consent": True,
        },
    )
    assert stored.status_code == 200, stored.text
    body = stored.json()
    assert body["provider_sent"] is False
    assert body["supported"] is False
    assert body["limitation"]
