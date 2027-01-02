"""History filters, unclear referents, schemas, research isolation and owner vault."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.models.checkpoints import CHECKPOINT_SCHEMA_VERSION

OWNER_KEY = "O" * 36
USER_KEY = "U" * 36
SECRET = "sk-synthetic-wave16-aaaa"


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    _pair(owner, OWNER_KEY)
    _pair(user, USER_KEY)
    owner.patch("/permissions/files.sandbox", json={"granted": True})
    owner.patch("/permissions/browser.research", json={"granted": True})
    owner.patch("/permissions/calendar.events", json={"granted": True})
    return cfg, app, owner, user, tmp_path


def test_history_filters_stay_on_the_calling_account(world):
    _cfg, _app, owner, user, _tmp = world
    owner.post("/conversations", json={"title": "Lab notes", "folder": "science"})
    owner.post("/conversations", json={"title": "Travel", "folder": "life"})
    archived = owner.post("/conversations", json={"title": "Old lab", "folder": "science"}).json()
    owner.patch(f"/conversations/{archived['conversation_id']}", json={"archived": True})
    owner.post("/notes", json={"title": "Sample", "content": "12 mL", "idempotency_key": "h1"})
    owner.post("/commands", json={"text": "calculate 2 + 2", "mode": "agent"})

    titles = [row["title"] for row in owner.get("/conversations", params={"q": "lab"}).json()]
    assert titles == ["Lab notes"]
    folders = [row["title"] for row in owner.get("/conversations", params={"folder": "life"}).json()]
    assert folders == ["Travel"]
    assert owner.get("/conversations").json()
    assert all(row["title"] != "Old lab" for row in owner.get("/conversations").json())
    archived_titles = [
        row["title"]
        for row in owner.get("/conversations", params={"include_archived": True}).json()
    ]
    assert "Old lab" in archived_titles

    empty = owner.get("/history/search", params={"q": "missing-topic"}).json()
    assert empty["conversations"] == []
    assert empty["notes"] == []
    assert empty["tasks"] == []
    assert empty["alternative_filters"]
    assert empty["filters"]["q"] == "missing-topic"

    hit = owner.get("/history/search", params={"q": "Sample"}).json()
    assert hit["notes"][0]["title"] == "Sample"
    assert "12 mL" not in str(hit["notes"])
    assert user.get("/history/search", params={"q": "Sample"}).json()["notes"] == []
    assert user.get("/conversations", params={"q": "Lab"}).json() == []

    page = owner.get("/tasks", params={"limit": 1, "offset": 0}).json()
    assert len(page) == 1
    deleted = owner.delete(
        f"/conversations/{archived['conversation_id']}",
        params={"confirmed": True},
    )
    assert deleted.status_code == 200
    left = owner.get("/conversations", params={"include_archived": True, "q": "Old"}).json()
    assert left == []
    assert owner.delete("/conversations/conv_missing").status_code == 404
    assert user.delete(f"/conversations/{archived['conversation_id']}").status_code == 404


def test_unclear_referent_and_unverified_question(world):
    _cfg, _app, owner, _user, tmp_path = world
    unclear = owner.post("/commands", json={"text": "change it", "mode": "plan"}).json()
    assert unclear["status"] == "planned"
    assert "Which item" in unclear["summary"]
    assert "Nothing ran" in unclear["summary"]

    follow = owner.post("/commands", json={"text": "add 2 to that", "mode": "agent"}).json()
    assert "earlier calculation" in follow["summary"]
    assert follow["status"] == "completed"

    calc = owner.post(
        "/commands", json={"text": "calculate 4 + 1", "mode": "ask", "session_id": "math1"}
    ).json()
    assert calc["summary"] == "4 + 1 = 5"
    added = owner.post(
        "/commands", json={"text": "add 2 to that", "mode": "ask", "session_id": "math1"}
    ).json()
    assert added["summary"] == "5 + 2 = 7"

    ask = owner.post(
        "/commands", json={"text": "What is the capital of France?", "mode": "ask"}
    ).json()
    assert ask["status"] == "completed"
    assert "not verified" in ask["summary"]
    assert "Paris" not in ask["summary"]
    agent = owner.post(
        "/commands", json={"text": "What is the capital of France?", "mode": "agent"}
    ).json()
    assert "not verified" in agent["summary"]
    assert list((tmp_path / "sandbox_workspace").rglob("*.md")) == []

    missing = owner.post("/commands", json={"text": "set a reminder", "mode": "plan"}).json()
    assert "timezone" in missing["summary"].lower() or "time" in missing["summary"].lower()
    write = owner.post("/commands", json={"text": "Write note AskSkip", "mode": "ask"}).json()
    assert write["status"] == "completed"
    assert "read-only" in write["summary"]


def test_schemas_secrets_restart_and_diagnostics(world):
    cfg, _app, owner, user, tmp_path = world
    conv = owner.post("/conversations", json={"title": "Typed", "folder": "lab"}).json()
    assert {"conversation_id", "account_id", "title", "folder", "archived", "updated_at"} <= set(conv)
    task = owner.post("/commands", json={"text": "Write note SchemaBody", "mode": "agent"}).json()
    assert task["task_id"].startswith("tsk_")
    assert task["correlation_id"].startswith("cor_")
    device = owner.get("/devices").json()[0]
    assert {"device_id", "account_id", "last_seen", "revoked"} <= set(device)
    me = owner.get("/session/me").json()
    assert me["role"] == "owner"
    assert me["account_id"] == "owner"

    audit = owner.get("/audit").json()
    assert audit
    assert "SchemaBody" not in str(audit)
    disk_hits = []
    for path in tmp_path.rglob("*"):
        if path.is_file() and path.suffix != ".md":
            raw = path.read_bytes()
            if OWNER_KEY.encode() in raw or cfg.encryption_key.encode() in raw:
                disk_hits.append(path.name)
            if SECRET.encode() in raw:
                disk_hits.append(path.name)
    assert disk_hits == []

    diag = owner.get("/diagnostics")
    assert diag.json()["request_id"] == diag.headers["x-request-id"]
    assert diag.json()["secrets_exposed"] is False
    assert cfg.encryption_key not in diag.text
    assert user.get("/owner/usage").status_code == 403

    raw = Fernet(cfg.encryption_key.encode()).decrypt((tmp_path / "state_checkpoint.enc").read_bytes())
    payload = json.loads(raw)
    assert payload["schema_version"] == CHECKPOINT_SCHEMA_VERSION

    fresh = create_app(cfg)
    again = TestClient(fresh)
    _pair(again, OWNER_KEY)
    restored = again.get(f"/tasks/{task['task_id']}").json()
    assert restored["status"] == "completed"
    assert fresh.state.vayu.tools.desktop._jobs == {}
    notes = list((tmp_path / "sandbox_workspace").rglob("*.md"))
    assert len(notes) == 1

    blocked = owner.post("/commands", json={"text": "open powershell", "mode": "agent"}).json()
    assert blocked["status"] == "blocked"
    denied = owner.get("/notes", headers={"Origin": "https://evil.example"})
    assert denied.status_code == 403


def test_research_isolation_and_offline_status(world):
    _cfg, app, owner, user, _tmp = world
    user.patch("/permissions/browser.research", json={"granted": True})
    owned = owner.post(
        "/research/query", json={"query": "Estimate study", "test_fixture": "conflict"}
    ).json()
    assert owned["conflict_detected"] is True
    assert owned["evidence"]
    assert owned["answer"]["text"]
    other = user.post(
        "/research/query", json={"query": "Estimate study", "test_fixture": "conflict"}
    ).json()
    assert other["research_id"] != owned["research_id"]
    assert user.get(f"/research/{owned['research_id']}").status_code == 404
    blocked = owner.post("/research/fetch-url", json={"url": "https://127.0.0.1/secret"})
    assert blocked.status_code == 403
    http = owner.post("/research/fetch-url", json={"url": "http://example.com/"})
    assert http.status_code == 403
    injected = owner.post(
        "/research/query", json={"query": "article", "test_fixture": "injection"}
    ).json()
    assert injected["status"] == "quarantined"
    status = owner.get("/providers/status").json()
    groq = next(row for row in status["providers"] if row["id"] == "groq")
    assert groq["status"] == "not_implemented"
    assert groq["inference"] == "not_implemented"
    models = user.get("/models").json()
    assert all("secret" not in str(row).lower() for row in models)
    assert app.state.vayu.research._cache == {} or all(
        key.startswith(("owner|", "user_b|")) for key in app.state.vayu.research._cache
    )


def test_owner_vault_lifecycle_without_live_calls(world):
    _cfg, app, owner, user, tmp_path = world
    assert user.get("/owner/credentials").status_code == 403
    assert user.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "nope", "secret_value": SECRET, "models": ["gpt-4o-mini"]},
    ).status_code == 403
    created = owner.post(
        "/owner/credentials",
        json={
            "provider": "openai",
            "label": "lab",
            "secret_value": SECRET,
            "project_group": "p1",
            "models": ["gpt-4o-mini"],
        },
    )
    assert created.status_code == 200
    body = created.json()
    assert SECRET not in created.text
    assert body["masked_hint"].endswith("aaaa")
    assert body["has_secret"] is True
    listed = owner.get("/owner/credentials").json()
    assert listed["total"] == 1
    assert SECRET not in str(listed)
    assert user.get("/owner/catalog").status_code == 403

    app.state.expire_reauth(owner.headers["Authorization"])
    stale = owner.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "late", "secret_value": SECRET + "bb", "models": []},
    )
    assert stale.status_code == 403
    assert stale.json()["detail"] == "reauth_required"
    fresh = owner.post("/owner/reauth", json={"pairing_key": OWNER_KEY})
    assert fresh.status_code == 200

    impact = owner.get(f"/owner/credentials/{body['credential_id']}/impact").json()
    assert impact["credential_id"] == body["credential_id"]
    assert SECRET not in str(impact)
    tested = owner.post(
        f"/owner/credentials/{body['credential_id']}/test",
        json={"simulated_status": 401},
    ).json()
    assert tested["ok"] is False
    assert tested["status"] == "invalid_credentials"
    assert SECRET not in str(tested)
    forbidden = owner.post(
        f"/owner/credentials/{body['credential_id']}/test",
        json={"simulated_status": 403},
    ).json()
    assert forbidden["ok"] is False
    assert forbidden["status"] == "entitlement_denied"
    assert forbidden["status"] != tested["status"]

    backup = owner.get("/owner/credentials/backup").json()
    assert backup["contains_secrets"] is False
    assert SECRET not in str(backup)
    revoked = owner.patch(
        f"/owner/credentials/{body['credential_id']}/status",
        json={"status": "revoked", "expected_version": body["version"]},
    )
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"
    assert SECRET not in revoked.text
    audit = owner.get("/owner/audit").json()
    assert SECRET not in str(audit)
    assert any(body["credential_id"] in str(event) for event in audit["vault_events"])
    disk = b"".join(path.read_bytes() for path in tmp_path.rglob("*") if path.is_file())
    # The vault file is encrypted; the raw secret must not appear as plaintext bytes.
    assert SECRET.encode() not in disk

    token = owner.headers["Authorization"]
    app.state.sessions[token]["expires"] = time.monotonic() - 1
    assert owner.get("/tasks").status_code == 401
    assert owner.post("/commands", json={"text": "calculate 1 + 1"}).status_code == 401
