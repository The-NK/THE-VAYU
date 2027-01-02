"""Typed tool validation, approval binding, and cancellation for WQ-361 through WQ-367."""

from __future__ import annotations

import hashlib
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "E" * 36


def _client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    headers = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    root = cfg.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return cfg, client, headers, root


def _preview(client: TestClient, headers: dict[str, str], source: str, destination: str):
    return client.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "rename", "source": source, "destination": destination}]},
    )


def test_wq361_typed_rename_checks_schema_and_approval_before_the_result(tmp_path, monkeypatch):
    _cfg, client, headers, root = _client(tmp_path, monkeypatch)
    (root / "sample.txt").write_bytes(b"Sample 7 used 12 mL")
    digest = hashlib.sha256(b"Sample 7 used 12 mL").hexdigest()
    preview = _preview(client, headers, "sample.txt", "renamed.txt")
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["ready_to_execute"] is True
    assert body["approval_id"]
    assert (root / "sample.txt").read_bytes() == b"Sample 7 used 12 mL"
    refused = client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": body["plan_id"],
            "approval_id": "fapr_not_the_preview",
            "payload_hash": body["payload_hash"],
        },
    )
    assert refused.status_code == 403
    assert refused.json()["detail"] == "invalid_approval_id"
    assert not (root / "renamed.txt").exists()
    executed = client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": body["plan_id"],
            "approval_id": body["approval_id"],
            "payload_hash": body["payload_hash"],
        },
    )
    assert executed.status_code == 200, executed.text
    assert not (root / "sample.txt").exists()
    assert hashlib.sha256((root / "renamed.txt").read_bytes()).hexdigest() == digest


def test_wq362_plan_preview_writes_no_note(tmp_path, monkeypatch):
    cfg, client, headers, _root = _client(tmp_path, monkeypatch)
    granted = client.patch("/permissions/files.sandbox", headers=headers, json={"granted": True})
    assert granted.status_code == 200, granted.text
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note preview-only-tool", "mode": "plan"},
    )
    assert planned.status_code == 200, planned.text
    body = planned.json()
    assert body["status"] == "planned"
    step = body["steps"][0]
    assert step["proposal"]["action_type"] == "create_note"
    assert step["input_schema"] == ["path", "content"]
    assert step["proposal"]["parameters"]["content"] == "preview-only-tool"
    assert step["status"] == "planned"
    workspace = cfg.data_dir / "sandbox_workspace"
    written = list(workspace.rglob("*.md")) if workspace.exists() else []
    assert written == []


def test_wq363_missing_destination_does_not_guess_a_rename(tmp_path, monkeypatch):
    _cfg, client, headers, root = _client(tmp_path, monkeypatch)
    (root / "sample.txt").write_bytes(b"keep-me")
    missing = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "rename", "source": "sample.txt"}]},
    )
    assert missing.status_code == 422
    assert missing.json()["detail"] == "missing_destination"
    assert (root / "sample.txt").read_bytes() == b"keep-me"
    wrong = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "rename", "source": "sample.txt", "destination": 12}]},
    )
    assert wrong.status_code == 422
    assert wrong.json()["detail"] == "wrong_type:destination"
    assert (root / "sample.txt").read_bytes() == b"keep-me"


def test_wq364_raw_shell_command_is_rejected_without_a_write(tmp_path, monkeypatch):
    cfg, client, headers, _root = _client(tmp_path, monkeypatch)
    refused = client.post(
        "/commands",
        headers=headers,
        json={"text": "Run powershell Get-Process", "mode": "agent"},
    )
    assert refused.status_code == 200, refused.text
    assert refused.json()["status"] == "failed"
    assert "Unsupported command" in refused.json()["summary"]
    workspace = cfg.data_dir / "sandbox_workspace"
    written = list(workspace.rglob("*")) if workspace.exists() else []
    assert [path for path in written if path.is_file()] == []


def test_wq365_cancel_after_typed_proposal_writes_nothing(tmp_path, monkeypatch):
    cfg, client, headers, _root = _client(tmp_path, monkeypatch)
    client.patch("/permissions/files.sandbox", headers=headers, json={"granted": True})
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note cancel-before-write", "mode": "plan"},
    ).json()
    assert planned["status"] == "planned"
    cancelled = client.post(f"/tasks/{planned['task_id']}/cancel", headers=headers)
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    confirm = client.post(
        f"/tasks/{planned['task_id']}/confirm",
        headers=headers,
        json={"approved": True, "device": "desktop", "plan_version": planned["plan_version"]},
    )
    assert confirm.status_code == 400
    workspace = cfg.data_dir / "sandbox_workspace"
    written = list(workspace.rglob("*.md")) if workspace.exists() else []
    assert written == []


def test_wq366_revised_intent_invalidates_the_old_approval(tmp_path, monkeypatch):
    cfg, client, headers, root = _client(tmp_path, monkeypatch)
    (root / "sample.txt").write_bytes(b"keep-me")
    preview = _preview(client, headers, "sample.txt", "old.txt").json()
    revised = client.post(
        "/files/bulk/revise",
        headers=headers,
        json={"plan_id": preview["plan_id"], "destination": "new.txt"},
    )
    assert revised.status_code == 200, revised.text
    stale = client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert stale.status_code == 409
    assert stale.json()["detail"] == "approval_cancelled"
    assert (root / "sample.txt").read_bytes() == b"keep-me"
    assert not (root / "old.txt").exists()
    assert not (root / "new.txt").exists()

    client.patch("/permissions/files.sandbox", headers=headers, json={"granted": True})
    planned = client.post(
        "/commands",
        headers=headers,
        json={"text": "Write note resume-after-cancel", "mode": "plan"},
    ).json()
    client.post(f"/tasks/{planned['task_id']}/cancel", headers=headers)
    restarted = TestClient(create_app(cfg))
    token = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    restored = {"Authorization": f"Bearer {token}"}
    task = restarted.get(f"/tasks/{planned['task_id']}", headers=restored)
    assert task.status_code == 200, task.text
    assert task.json()["status"] == "cancelled"
    confirm = restarted.post(
        f"/tasks/{planned['task_id']}/confirm",
        headers=restored,
        json={"approved": True, "device": "desktop", "plan_version": planned["plan_version"]},
    )
    assert confirm.status_code == 400
    workspace = cfg.data_dir / "sandbox_workspace"
    written = list(workspace.rglob("*.md")) if workspace.exists() else []
    assert written == []


def test_wq367_valid_rename_still_runs_after_a_missing_destination(tmp_path, monkeypatch):
    _cfg, client, headers, root = _client(tmp_path, monkeypatch)
    (root / "sample.txt").write_bytes(b"keep-me")
    missing = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "rename", "source": "sample.txt"}]},
    )
    assert missing.status_code == 422
    preview = _preview(client, headers, "sample.txt", "fixed.txt").json()
    executed = client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert executed.status_code == 200, executed.text
    assert (root / "fixed.txt").read_bytes() == b"keep-me"
    assert not (root / "sample.txt").exists()
