"""Synthetic external form approval, stale confirmation, cancel, and resume."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "E" * 36
USER_KEY = "F" * 36
RECIPIENT = "review.desk"
CONTENTS = "Harmless synthetic form note."


def _world(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    other = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    other.headers["Authorization"] = (
        "Bearer " + other.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    return cfg, owner, other


def _preview(client: TestClient, **overrides) -> dict:
    body = {"recipient": RECIPIENT, "contents": CONTENTS}
    body.update(overrides)
    response = client.post("/forms/external/preview", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def _outbox(client: TestClient) -> dict:
    response = client.get("/forms/external/outbox")
    assert response.status_code == 200, response.text
    return response.json()


def test_wq218_preview_names_recipient_and_sends_nothing(tmp_path, monkeypatch):
    _cfg, owner, other = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    assert preview["recipient"] == RECIPIENT
    assert preview["contents"] == CONTENTS
    assert preview["destination"] == "test-outbox"
    assert preview["sent"] is False
    assert preview["status"] == "pending_approval"
    assert "Nothing has been sent" in preview["explanation"]
    assert _outbox(owner)["count"] == 0
    assert other.get("/forms/external/outbox").json()["count"] == 0


def test_wq217_approved_submission_writes_one_receipt(tmp_path, monkeypatch):
    _cfg, owner, _other = _world(tmp_path, monkeypatch)
    assert _outbox(owner)["count"] == 0
    preview = _preview(owner)
    submitted = owner.post(
        "/forms/external/submit",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "approval_digest": preview["approval_digest"],
        },
    )
    assert submitted.status_code == 200, submitted.text
    body = submitted.json()
    assert body["sent"] is True
    receipt = body["receipt"]
    assert receipt["recipient"] == RECIPIENT
    assert receipt["contents"] == CONTENTS
    assert receipt["destination"] == "test-outbox"
    assert receipt["approval_digest"] == preview["approval_digest"]
    observed = _outbox(owner)
    assert observed["count"] == 1
    assert observed["receipts"][0]["receipt_id"] == receipt["receipt_id"]
    replay = owner.post(
        "/forms/external/submit",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "approval_digest": preview["approval_digest"],
        },
    )
    assert replay.status_code == 409
    assert replay.json()["detail"] == "approval_already_consumed"
    assert _outbox(owner)["count"] == 1


def test_wq219_changed_contents_and_expired_confirmation_need_a_new_preview(tmp_path, monkeypatch):
    _cfg, owner, _other = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    revised = owner.post(
        "/forms/external/revise",
        json={
            "plan_id": preview["plan_id"],
            "recipient": "other.desk",
            "contents": "Changed synthetic form note.",
        },
    )
    assert revised.status_code == 200, revised.text
    fresh = revised.json()
    assert fresh["approval_digest"] != preview["approval_digest"]
    assert fresh["recipient"] == "other.desk"
    stale = owner.post(
        "/forms/external/submit",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "approval_digest": preview["approval_digest"],
        },
    )
    assert stale.status_code == 409
    assert stale.json()["detail"] == "stale_approval"
    assert stale.json()["preview"]["approval_digest"] == fresh["approval_digest"]
    assert _outbox(owner)["count"] == 0

    expired = _preview(owner, ttl_seconds=0)
    late = owner.post(
        "/forms/external/submit",
        json={
            "plan_id": expired["plan_id"],
            "approval_id": expired["approval_id"],
            "approval_digest": expired["approval_digest"],
        },
    )
    assert late.status_code == 409
    assert late.json()["detail"] == "approval_expired"
    assert late.json()["preview"]["approval_digest"] != expired["approval_digest"]
    assert late.json()["preview"]["sent"] is False
    assert _outbox(owner)["count"] == 0


def test_wq220_submit_before_authorization_writes_nothing(tmp_path, monkeypatch):
    _cfg, owner, other = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    denied = owner.post("/forms/external/submit", json={"plan_id": preview["plan_id"]})
    assert denied.status_code == 409
    assert denied.json()["detail"] == "approval_required"
    foreign = other.post(
        "/forms/external/submit",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "approval_digest": preview["approval_digest"],
        },
    )
    assert foreign.status_code == 404
    assert _outbox(owner)["count"] == 0
    assert _outbox(other)["count"] == 0


def test_wq221_wq222_cancel_while_waiting_survives_restart(tmp_path, monkeypatch):
    cfg, owner, other = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    cancelled = owner.post("/forms/external/cancel", json={"plan_id": preview["plan_id"]})
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["sent"] is False
    blocked = owner.post(
        "/forms/external/submit",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "approval_digest": preview["approval_digest"],
        },
    )
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "approval_cancelled"
    assert _outbox(owner)["count"] == 0

    restarted = TestClient(create_app(cfg))
    restarted.headers["Authorization"] = (
        "Bearer "
        + restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    resumed = restarted.post("/forms/external/resume", json={"plan_id": preview["plan_id"]})
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["status"] == "cancelled"
    assert resumed.json()["sent"] is False
    assert resumed.json()["outbox_count"] == 0
    foreign = TestClient(create_app(cfg))
    foreign.headers["Authorization"] = (
        "Bearer " + foreign.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    assert foreign.post("/forms/external/resume", json={"plan_id": preview["plan_id"]}).status_code == 404
    assert other.get("/forms/external/outbox").json()["count"] == 0


def test_wq223_fresh_approval_after_stale_reject_sends_once(tmp_path, monkeypatch):
    _cfg, owner, _other = _world(tmp_path, monkeypatch)
    preview = _preview(owner)
    revised = owner.post(
        "/forms/external/revise",
        json={
            "plan_id": preview["plan_id"],
            "recipient": RECIPIENT,
            "contents": "Recovered synthetic form note.",
        },
    ).json()
    stale = owner.post(
        "/forms/external/submit",
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "approval_digest": preview["approval_digest"],
        },
    )
    assert stale.status_code == 409
    sent = owner.post(
        "/forms/external/submit",
        json={
            "plan_id": revised["plan_id"],
            "approval_id": revised["approval_id"],
            "approval_digest": revised["approval_digest"],
        },
    )
    assert sent.status_code == 200, sent.text
    assert sent.json()["receipt"]["contents"] == "Recovered synthetic form note."
    assert _outbox(owner)["count"] == 1
