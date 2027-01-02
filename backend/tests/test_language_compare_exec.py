"""Requested answer language, retrieved comparison facts, drafts, and stale proof."""

from __future__ import annotations

import subprocess
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.safety.evidence import assess_proof_applicability

OWNER_KEY = "P" * 36
USER_B_KEY = "Q" * 36
ROOT = Path(__file__).resolve().parents[2]


def _client(tmp_path: Path, monkeypatch) -> tuple[TestClient, object]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    )
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client, app


def test_r8605_requested_language_keeps_code_and_math(tmp_path, monkeypatch):
    client, _app = _client(tmp_path, monkeypatch)
    hindi = client.post(
        "/answer/assist",
        json={
            "task": "education",
            "prompt": "Explain `def add(a, b):`",
            "style": "beginner",
            "language": "hi",
        },
    ).json()
    assert hindi["language"] == "hi"
    assert hindi["language_supported"] is True
    assert "शुरुआती सहायता" in hindi["explanation"]
    assert hindi["preserved_syntax"] == "def add(a, b):"
    assert "`def add(a, b):`" in hindi["explanation"]
    telugu = client.post(
        "/answer/assist",
        json={"task": "education", "prompt": "compare fractions", "style": "concise", "language": "te"},
    ).json()
    assert telugu["language"] == "te"
    assert "చిన్న సహాయం" in telugu["explanation"]
    math = client.post(
        "/answer/assist",
        json={
            "task": "education",
            "prompt": "What is 6 times 7?",
            "language": "hi",
        },
    ).json()
    assert math["expression"] == "6 * 7"
    assert math["result"] == "42"
    assert "6 * 7" in math["explanation"]
    assert "42" in math["explanation"]
    unsupported = client.post(
        "/answer/assist",
        json={"task": "education", "prompt": "compare fractions", "language": "fr"},
    ).json()
    assert unsupported["requested_language"] == "fr"
    assert unsupported["language"] == "en"
    assert unsupported["language_supported"] is False
    assert "not supported" in unsupported["note"]


def test_r10401_comparison_uses_retrieved_prices_not_marketing(tmp_path, monkeypatch):
    client, app = _client(tmp_path, monkeypatch)
    researched = client.post(
        "/research/query",
        json={"query": "Compare plan prices", "test_fixture": "price_facts", "force_refresh": True},
    ).json()
    compared = client.post(
        "/research/compare",
        json={"research_id": researched["research_id"], "region": "IN", "target_unit": "month"},
    ).json()
    assert compared["fact_basis"] == "retrieved"
    assert compared["marketing_ignored"] is True
    assert compared["lowest_known_option"] == "South plan"
    assert compared["criteria"] == ["list_price", "currency", "region", "unit", "as_of"]
    assert "https://prices.example.org/south" in compared["citations"]
    blob = compared["recommendation"] + str(compared["options"])
    assert "Best value" not in blob
    assert "Award-winning" not in blob
    assert compared["purchase_executed"] is False
    other = TestClient(app)
    other_token = other.post("/pair", headers={"Authorization": f"Bearer {USER_B_KEY}"}).json()["token"]
    denied = other.post(
        "/research/compare",
        headers={"Authorization": f"Bearer {other_token}"},
        json={"research_id": researched["research_id"]},
    )
    assert denied.status_code == 404
    plain = client.post(
        "/research/query",
        json={"query": "Estimate study", "test_fixture": "conflict", "force_refresh": True},
    ).json()
    missing = client.post(
        "/research/compare",
        json={"research_id": plain["research_id"], "region": "IN", "target_unit": "month"},
    ).json()
    assert missing["conditional_only"] is True
    assert missing["lowest_known_option"] is None
    assert missing["fact_basis"] == "retrieved"


def test_at150_draft_keeps_target_and_writes_nothing(tmp_path, monkeypatch):
    client, app = _client(tmp_path, monkeypatch)
    client.patch("/permissions/calendar.events", json={"granted": True})
    client.patch("/permissions/apps.messaging", json={"granted": True})
    tools = app.state.vayu.tools
    draft = client.post(
        "/commands",
        json={"text": "Draft calendar entry Lab review tomorrow 10:00", "mode": "plan"},
    ).json()
    assert draft["steps"][0]["proposal"]["parameters"] == {
        "title": "Lab review",
        "when": "tomorrow 10:00",
    }
    assert tools.calendar_events == {}
    message = client.post(
        "/commands",
        json={"text": "Draft message to Ada saying the sample is ready", "mode": "agent"},
    ).json()
    assert message["steps"][0]["proposal"]["parameters"]["recipient"] == "Ada"
    assert "Nothing was sent" in message["summary"]
    assert tools.sent_messages == []
    send = client.post(
        "/commands",
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert send["status"] == "awaiting_confirmation"
    assert tools.sent_messages == []


def test_r9109_synthetic_and_authorized_attachments_are_verified(tmp_path, monkeypatch):
    import base64

    client, app = _client(tmp_path, monkeypatch)
    synthetic = client.post(
        "/attachments",
        json={
            "filename": "synthetic.txt",
            "content_type": "text/plain",
            "content_base64": base64.b64encode(b"Synthetic sample used 12 mL").decode("ascii"),
            "task_id": "task_eval",
        },
    ).json()
    assert synthetic["extracted_text"] == "Synthetic sample used 12 mL"
    synthetic_summary = client.post(f"/attachments/{synthetic['attachment_id']}/summary").json()
    assert "12 mL" in synthetic_summary["summary"]
    assert synthetic_summary["provider_sent"] is False
    authorized = client.post(
        "/attachments",
        json={
            "filename": "owner-authorized.txt",
            "content_type": "text/plain",
            "content_base64": base64.b64encode(b"Owner authorized note says 15 mL").decode("ascii"),
            "task_id": "task_eval",
        },
    ).json()
    assert authorized["extracted_text"] == "Owner authorized note says 15 mL"
    authorized_summary = client.post(f"/attachments/{authorized['attachment_id']}/summary").json()
    assert "15 mL" in authorized_summary["summary"]
    assert "12 mL" not in authorized_summary["summary"]
    other = TestClient(app)
    other_token = other.post("/pair", headers={"Authorization": f"Bearer {USER_B_KEY}"}).json()["token"]
    denied = other.get(
        f"/attachments/{authorized['attachment_id']}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert denied.status_code == 404
    blocked = client.post(
        "/attachments",
        json={
            "filename": "tool.exe",
            "content_type": "application/x-msdownload",
            "content_base64": base64.b64encode(b"MZ").decode("ascii"),
            "task_id": "task_eval",
        },
    )
    assert blocked.status_code == 422


def test_r10408_comparison_cites_retrieved_sources_without_endorsement(tmp_path, monkeypatch):
    client, _app = _client(tmp_path, monkeypatch)
    researched = client.post(
        "/research/query",
        json={"query": "Compare plan prices", "test_fixture": "price_facts", "force_refresh": True},
    ).json()
    compared = client.post(
        "/research/compare",
        json={"research_id": researched["research_id"], "region": "IN", "target_unit": "month"},
    ).json()
    assert compared["citations"] == [
        "https://prices.example.org/north",
        "https://prices.example.org/south",
    ]
    recommendation = compared["recommendation"].lower()
    assert "best value" not in recommendation
    assert "award-winning" not in recommendation
    assert compared["purchase_executed"] is False


def test_exec009_stale_proof_is_not_a_current_pass():
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    stale = assess_proof_applicability(
        {"tested_sha": "caf5fb63cc7f546c77072e76631d86d7ad40d736", "status": "pass"},
        head,
    )
    assert stale["current_pass"] is False
    assert "Stale proof" in stale["annotation"]
    assert "caf5fb63cc7f546c77072e76631d86d7ad40d736" in stale["annotation"]
    current = assess_proof_applicability({"tested_sha": head, "status": "pass"}, head)
    assert current["current_pass"] is True
