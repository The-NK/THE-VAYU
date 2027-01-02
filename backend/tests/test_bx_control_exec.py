"""Backend checks for action policy, modes, recovery, budget, cache, and session clear."""

from __future__ import annotations

import hashlib
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.safety.policy_engine import ActionProposal, PolicyEngine, PolicyVerdict

OWNER_KEY = "N" * 36
USER_B_KEY = "P" * 36
USER_C_KEY = "Q" * 36


def _make(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, object, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY},user_c:{USER_C_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_bx073_policy_matrix_blocks_unknown_and_payment(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    engine = PolicyEngine()
    payment = engine.evaluate(
        ActionProposal(action_type="send_payment", summary="Send $50", raw_utterance="Pay Alex 50")
    )
    assert payment.verdict == PolicyVerdict.HARD_BLOCK
    unknown = engine.evaluate(ActionProposal(action_type="teleport_satellite", summary="Teleport"))
    assert unknown.verdict == PolicyVerdict.HARD_BLOCK
    assert unknown.rule_id == "BLOCK_UNKNOWN_ACTION"
    calc = client.post("/commands", headers=owner, json={"text": "calculate 2 + 2", "mode": "ask"}).json()
    assert calc["status"] == "completed"
    assert calc["stages"][0]["effect"] == "read_only"
    blocked = client.post(
        "/commands", headers=owner, json={"text": "Pay Maya 500 rupees", "mode": "agent"}
    ).json()
    assert blocked["status"] == "blocked"
    refused = client.post(
        "/commands", headers=owner, json={"text": "Teleport the satellite", "mode": "agent"}
    ).json()
    assert refused["status"] in {"failed", "blocked", "unsupported"}
    assert refused["status"] != "completed"


def test_bx074_changed_scope_and_replay_are_rejected(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = app.state.vayu.config.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    (root / "draft.txt").write_text("DRAFT", encoding="utf-8")
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "draft.txt", "destination": "contact-a.txt"}]},
    ).json()
    revised = client.post(
        "/files/bulk/revise",
        headers=owner,
        json={"plan_id": preview["plan_id"], "destination": "contact-b.txt"},
    ).json()
    stale = client.post(
        "/files/bulk/execute",
        headers=owner,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert stale.status_code == 409
    assert (root / "draft.txt").read_text(encoding="utf-8") == "DRAFT"
    other = TestClient(app)
    stolen = other.post(
        "/files/bulk/execute",
        headers=_pair(other, USER_B_KEY),
        json={
            "plan_id": revised["plan_id"],
            "approval_id": revised["approval_id"],
            "payload_hash": revised["payload_hash"],
        },
    )
    assert stolen.status_code == 404
    assert (root / "draft.txt").exists()


def test_bx077_payment_and_credential_entry_stay_blocked(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    payment = client.post(
        "/commands", headers=owner, json={"text": "Pay Maya 500 rupees", "mode": "agent"}
    ).json()
    assert payment["status"] == "blocked"
    assert payment["block_category"] == "financial_payment"
    stored = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "login", "value": "password hunter2", "purpose": "account"},
    )
    assert stored.status_code in {400, 403, 422}
    assert "hunter2" not in str(client.get("/memory", headers=owner).json())
    user = TestClient(create_app(_cfg))
    denied = user.post(
        "/owner/credentials",
        headers=_pair(user, USER_B_KEY),
        json={"provider": "openai", "label": "nope", "secret_value": "sk-user-blocked-value"},
    )
    assert denied.status_code == 403


def test_bx078_action_receipt_omits_the_secret(tmp_path, monkeypatch):
    secret = "sk-bx-receipt-secret-19"
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "receipt", "secret_value": secret},
    )
    assert added.status_code == 200, added.text
    audit = client.get("/audit", headers=owner)
    assert audit.status_code == 200
    assert secret not in audit.text
    assert secret not in client.get("/owner/audit", headers=owner).text


def test_bx079_same_request_stays_inside_the_selected_mode(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    prompt = "Write note ModeBound"
    asked = client.post("/commands", headers=owner, json={"text": prompt, "mode": "ask"}).json()
    assert asked["status"] == "completed"
    assert "read-only" in asked["summary"]
    planned = client.post("/commands", headers=owner, json={"text": prompt, "mode": "plan"}).json()
    assert planned["status"] == "planned"
    denied = client.post("/commands", headers=owner, json={"text": prompt, "mode": "agent"}).json()
    assert denied["status"] == "failed"
    notes = list(Path(app.state.vayu.sandbox.workspace_dir).rglob("*.md"))
    assert notes == []
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    written = client.post("/commands", headers=owner, json={"text": prompt, "mode": "agent"}).json()
    assert written["status"] == "completed"
    saved = list(Path(app.state.vayu.sandbox.workspace_dir).rglob("*.md"))
    assert len(saved) == 1


def test_bx080_plan_records_dependencies_and_runs_nothing(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    planned = client.post(
        "/commands",
        headers=owner,
        json={"text": "Write note buy coffee then List notes", "mode": "plan"},
    ).json()
    assert planned["status"] == "planned"
    assert planned["steps"][0]["proposal"]["action_type"] == "create_note"
    assert planned["stages"][1]["depends_on"] == 0
    assert planned["stages"][1]["effect"] == "read_only"
    listed = client.post("/commands", headers=owner, json={"text": "List notes", "mode": "agent"}).json()
    assert "buy coffee" not in listed["summary"]


def test_bx081_unverified_desktop_result_is_not_marked_done(tmp_path, monkeypatch):
    _cfg, app, _client = _make(tmp_path, monkeypatch)
    phone = TestClient(app)
    pc = TestClient(app)
    phone.headers.update(_pair(phone, OWNER_KEY))
    pc.headers.update(_pair(pc, OWNER_KEY))
    phone.patch("/permissions/desktop.control", json={"granted": True})
    pc.post("/desktop/poll", json={"enabled": True})
    task = phone.post(
        "/commands",
        json={"text": 'type "hello" in notepad', "device": "android", "mode": "agent"},
    ).json()
    assert task["status"] == "awaiting_confirmation"
    approved = phone.post(
        f"/tasks/{task['task_id']}/confirm",
        json={
            "approved": True,
            "approval_id": task["approval_id"],
            "approval_digest": task["approval_digest"],
            "plan_version": task["plan_version"],
        },
    )
    assert approved.status_code == 200, approved.text
    job = pc.post("/desktop/poll", json={"enabled": True}).json()["job"]
    assert job is not None
    recorded = pc.post(
        f"/desktop/jobs/{job['job_id']}/result",
        json={"outcome": "unverified", "detail": "The typed text was not observed."},
    )
    assert recorded.status_code == 200, recorded.text
    stored = phone.get(f"/tasks/{task['task_id']}").json()
    assert stored["status"] != "completed"
    assert stored["status"] == "uncertain"
    phone.patch("/permissions/files.sandbox", json={"granted": True})
    failed = phone.post("/notes", json={"title": "Kept", "content": "original"})
    assert failed.status_code == 200
    notes_path = app.state.vayu.config.data_dir / "notes.enc"
    notes_path.unlink()
    notes_path.mkdir()
    broken = phone.post("/notes", json={"title": "Lost", "content": "should not store"})
    assert broken.status_code == 503
    notes_path.rmdir()
    listed = phone.get("/notes").json()
    assert [note["content"] for note in listed] == ["original"]


def test_bx082_restart_keeps_approval_and_does_not_send(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    client.patch("/permissions/apps.messaging", headers=owner, json={"granted": True})
    pending = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert pending["status"] == "awaiting_confirmation"
    restarted = TestClient(create_app(cfg))
    headers = _pair(restarted, OWNER_KEY)
    resumed = restarted.post(f"/tasks/{pending['task_id']}/resume", headers=headers)
    assert resumed.status_code == 200, resumed.text
    body = resumed.json()
    assert body["status"] == "awaiting_confirmation"
    assert body["approval_id"] == pending["approval_id"]
    assert restarted.app.state.vayu.tools.sent_messages == []


def test_bx084_step_and_spend_limits_stop_before_execution(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    overflow = client.post(
        "/commands",
        headers=owner,
        json={
            "text": "List events then List events then List events then List events then List events then List events",
            "mode": "agent",
        },
    ).json()
    assert overflow["status"] == "failed"
    assert overflow["summary"] == "Too many steps. Nothing ran."
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "openai",
            "label": "paid",
            "secret_value": "sk-bx-budget-openai-1100",
            "models": ["gpt-4o-mini"],
        },
    )
    assert added.status_code == 200, added.text
    client.patch("/owner/catalog/gpt-4o-mini", headers=owner, json={"enabled": True})
    limited = client.patch(
        "/owner/budget",
        headers=owner,
        json={"daily_limit_usd": 0.0001, "hard_stop": True, "per_task_limit_usd": 0.50},
    )
    assert limited.status_code == 200, limited.text
    preview = client.post(
        "/owner/spend/preview",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    ).json()
    assert preview["within_budget"] is False
    assert preview["started"] is False
    assert preview["paid_called"] is False


def test_bx099_local_rules_refuse_an_unsupported_plan(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    planned = client.post(
        "/commands",
        headers=owner,
        json={"text": "calculate 2 + 2", "mode": "plan"},
    ).json()
    assert planned["steps"][0]["skill_id"] == "math.calculator"
    refused = client.post(
        "/commands",
        headers=owner,
        json={"text": "Deploy the production cluster", "mode": "agent"},
    ).json()
    assert refused["status"] != "completed"
    assert "deploy" in refused["summary"].lower() or "unsupported" in refused["summary"].lower()
    routed = client.post(
        "/providers/route",
        headers=owner,
        json={"text": "Name one primary color."},
    ).json()
    assert routed["model_id"] == "vayu-local-rules-v1"


def test_bx101_research_cache_does_not_cross_accounts(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    user_b = _pair(client, USER_B_KEY)
    user_c = _pair(client, USER_C_KEY)
    first = client.post(
        "/research/query",
        headers=user_b,
        json={"query": "latency cache", "test_fixture": "freshness_mix", "force_refresh": True},
    ).json()
    assert first["cached"] is False
    second = client.post(
        "/research/query",
        headers=user_b,
        json={"query": "latency cache", "test_fixture": "freshness_mix"},
    ).json()
    assert second["cached"] is True
    other = client.post(
        "/research/query",
        headers=user_c,
        json={"query": "latency cache", "test_fixture": "freshness_mix"},
    ).json()
    assert other["cached"] is False
    assert other["research_id"] != first["research_id"]
    hidden = client.get(f"/research/{first['research_id']}", headers=user_c)
    assert hidden.status_code == 404


def test_bx102_clear_requires_confirmation_and_keeps_notes(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True, "account_id": "user_b"})
    note = client.post(
        "/notes", headers=user_b, json={"title": "Keep", "content": "note-stays"}
    ).json()
    conversation = client.post(
        "/conversations", headers=user_b, json={"title": "Lab topic", "folder": "lab"}
    ).json()
    refused = client.delete(f"/conversations/{conversation['conversation_id']}", headers=user_b)
    assert refused.status_code == 409
    assert client.get("/conversations", headers=user_b).json()
    deleted = client.delete(
        f"/conversations/{conversation['conversation_id']}",
        headers=user_b,
        params={"confirmed": True},
    )
    assert deleted.status_code == 200, deleted.text
    assert client.get("/conversations", headers=user_b).json() == []
    kept = client.get(f"/notes/{note['note_id']}", headers=user_b).json()
    assert kept["content"] == "note-stays"
    client.post(
        "/voice/speech-scope",
        headers=user_b,
        json={"selection": "local", "approved_scope": "local_transcription", "consent": False},
    )
    other_scope = client.get("/voice/speech-scope", headers=_pair(client, USER_C_KEY)).json()
    assert other_scope.get("provider") != "local" or other_scope.get("consent") is False


def test_bx114_research_proposal_sends_nothing(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    researched = client.post(
        "/research/query",
        headers=owner,
        json={"query": "Estimate study", "test_fixture": "conflict", "force_refresh": True},
    ).json()
    assert researched["conflict_detected"] is True
    client.patch("/permissions/apps.messaging", headers=owner, json={"granted": True})
    proposal = client.post(
        "/commands",
        headers=owner,
        json={"text": "Draft message to Ada saying the sources conflict", "mode": "plan"},
    ).json()
    assert proposal["status"] in {"planned", "completed", "awaiting_confirmation"}
    assert app.state.vayu.tools.sent_messages == []
    send = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send message to Ada saying the sources conflict", "mode": "agent"},
    ).json()
    assert send["status"] == "awaiting_confirmation"
    assert app.state.vayu.tools.sent_messages == []
