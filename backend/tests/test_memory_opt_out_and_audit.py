"""AX-21.2 memory opt-out writes and account-scoped audit listing."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_B_KEY = "B" * 36


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(
        env="development",
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_memory_opt_out_blocks_later_writes_and_survives_restart(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    assert client.post(
        "/memory/preferences", headers=owner, json={"key": "keep", "value": "EXISTING-MARKER"}
    ).status_code == 200
    assert client.patch("/memory/settings", headers=owner, json={"enabled": False}).json()[
        "memory_enabled"
    ] is False
    assert client.post(
        "/memory/preferences", headers=owner, json={"key": "keep", "value": "NEW-WRITE-MARKER"}
    ).status_code == 403
    assert client.post(
        "/memory/preferences", headers=owner, json={"key": "fresh", "value": "FRESH-MARKER"}
    ).status_code == 403
    assert client.post(
        "/memory/projects", headers=owner, json={"name": "OptOutProject", "summary": "PROJECT-MARKER"}
    ).status_code == 403
    assert client.post(
        "/routines",
        headers=owner,
        json={"name": "OptOutRoutine", "trigger": "weekdays 09:00", "command_template": "What is 2 + 2?"},
    ).status_code == 403
    client.post("/commands", headers=owner, json={"text": "What is 2 + 2?", "mode": "ask"})

    restarted = TestClient(create_app(app.state.vayu.config))
    again = _pair(restarted, OWNER_KEY)
    memory = restarted.get("/memory", headers=again).json()
    assert memory["memory_enabled"] is False
    values = [item["value"] for item in memory["preferences"]]
    assert values == ["EXISTING-MARKER"]
    assert memory["projects"] == []
    assert restarted.get("/routines", headers=again).json() == []
    assert "NEW-WRITE-MARKER" not in str(memory)
    assert "PROJECT-MARKER" not in str(memory)


def test_audit_list_and_reverse_stay_on_the_creating_account(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client, OWNER_KEY)
    user_b = _pair(client, USER_B_KEY)
    assert client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True}).status_code == 200
    created = client.post(
        "/commands",
        headers=owner,
        json={"text": "Create note AuditProbe with OWNER-AUDIT-MARKER", "mode": "agent"},
    ).json()
    assert created["status"] == "completed"
    owner_audit = client.get("/audit", headers=owner).json()
    assert owner_audit
    assert all(entry["account_id"] == "owner" for entry in owner_audit)
    entry_id = created["reversible_entry_ids"][0]
    b_audit = client.get("/audit", headers=user_b).json()
    assert b_audit == []
    foreign = client.post(f"/audit/{entry_id}/reverse", headers=user_b)
    missing = client.post("/audit/aud_missing/reverse", headers=user_b)
    assert foreign.status_code == 404
    assert missing.status_code == 404
    assert foreign.json()["detail"] == missing.json()["detail"]
    workspace = app.state.vayu.config.sandbox_workspace_dir
    saved = list(workspace.rglob("*.md"))
    assert any("OWNER-AUDIT-MARKER" in path.read_text(encoding="utf-8") for path in saved)
