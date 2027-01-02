"""Rollback preview, conflict preservation, account denial, and resume checks."""

from __future__ import annotations

import hashlib
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "g" * 36
USER_B_KEY = "h" * 36


def _make(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _root(cfg: VayuConfig, account: str = "owner") -> Path:
    root = cfg.data_dir / "file_grants" / hashlib.sha256(account.encode()).hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _rename_batch(client: TestClient, headers: dict[str, str], root: Path) -> str:
    (root / "one.txt").write_bytes(b"ONE")
    (root / "two.txt").write_bytes(b"TWO")
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={
            "operations": [
                {"op": "rename", "source": "one.txt", "destination": "uno.txt"},
                {"op": "rename", "source": "two.txt", "destination": "dos.txt"},
            ]
        },
    )
    assert preview.status_code == 200, preview.text
    plan = preview.json()
    executed = client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": plan["plan_id"],
            "approval_id": plan["approval_id"],
            "payload_hash": plan["payload_hash"],
        },
    )
    assert executed.status_code == 200, executed.text
    return executed.json()["batch_id"]


def test_wq322_rollback_preview_moves_nothing(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    root = _root(cfg)
    batch_id = _rename_batch(client, owner, root)
    (root / "uno.txt").write_bytes(b"EDITED")
    preview = client.post(
        "/files/bulk/rollback/preview",
        headers=owner,
        json={"batch_id": batch_id},
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["dispatched"] is False
    assert body["mutated"] is False
    assert body["compatible"] == [{"source": "dos.txt", "destination": "two.txt"}]
    assert any(item["reason"] == "rollback_source_changed" for item in body["conflicts"])
    assert (root / "uno.txt").read_bytes() == b"EDITED"
    assert (root / "dos.txt").read_bytes() == b"TWO"
    assert not (root / "one.txt").exists()
    assert not (root / "two.txt").exists()


def test_wq323_external_edit_is_preserved_and_compatible_file_returns(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    root = _root(cfg)
    batch_id = _rename_batch(client, owner, root)
    (root / "uno.txt").write_bytes(b"EDITED")
    rolled = client.post(
        "/files/bulk/rollback",
        headers=owner,
        json={"batch_id": batch_id, "confirmed": True},
    )
    assert rolled.status_code == 200, rolled.text
    body = rolled.json()
    assert body["status"] == "partial"
    assert body["restored_count"] == 1
    assert any(item["reason"] == "rollback_source_changed" for item in body["conflicts"])
    assert (root / "uno.txt").read_bytes() == b"EDITED"
    assert not (root / "one.txt").exists()
    assert (root / "two.txt").read_bytes() == b"TWO"
    assert not (root / "dos.txt").exists()


def test_wq324_other_account_cannot_rollback_owner_batch(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    root = _root(cfg)
    batch_id = _rename_batch(client, owner, root)
    denied = client.post(
        "/files/bulk/rollback",
        headers=_pair(client, USER_B_KEY),
        json={"batch_id": batch_id, "confirmed": True},
    )
    assert denied.status_code == 404
    assert (root / "uno.txt").read_bytes() == b"ONE"
    assert (root / "dos.txt").read_bytes() == b"TWO"


def test_wq325_limited_rollback_stops_before_the_second_file(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    root = _root(cfg)
    batch_id = _rename_batch(client, owner, root)
    stopped = client.post(
        "/files/bulk/rollback",
        headers=owner,
        json={"batch_id": batch_id, "confirmed": True, "max_operations": 1},
    )
    assert stopped.status_code == 200, stopped.text
    body = stopped.json()
    assert body["status"] == "partial"
    assert body["restored_count"] == 1
    assert body["pending_count"] == 1
    restored = [path.name for path in root.iterdir() if path.suffix == ".txt"]
    assert len(restored) == 2


def test_wq326_restart_resumes_only_the_pending_rollback(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    root = _root(cfg)
    batch_id = _rename_batch(client, owner, root)
    first = client.post(
        "/files/bulk/rollback",
        headers=owner,
        json={"batch_id": batch_id, "confirmed": True, "max_operations": 1},
    ).json()
    assert first["pending_count"] == 1
    restarted = TestClient(create_app(cfg))
    resumed_owner = _pair(restarted)
    hidden = restarted.post(
        "/files/bulk/rollback",
        headers=_pair(restarted, USER_B_KEY),
        json={"batch_id": batch_id, "confirmed": True},
    )
    assert hidden.status_code == 404
    resumed = restarted.post(
        "/files/bulk/rollback",
        headers=resumed_owner,
        json={"batch_id": batch_id, "confirmed": True},
    )
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["status"] == "rolled_back"
    assert resumed.json()["restored_count"] == 1
    assert (root / "one.txt").read_bytes() == b"ONE"
    assert (root / "two.txt").read_bytes() == b"TWO"
    again = restarted.post(
        "/files/bulk/rollback",
        headers=resumed_owner,
        json={"batch_id": batch_id, "confirmed": True},
    )
    assert again.status_code == 409


def test_wq327_repeat_after_conflict_still_preserves_the_edit(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    root = _root(cfg)
    batch_id = _rename_batch(client, owner, root)
    (root / "uno.txt").write_bytes(b"EDITED")
    first = client.post(
        "/files/bulk/rollback",
        headers=owner,
        json={"batch_id": batch_id, "confirmed": True},
    ).json()
    assert first["status"] == "partial"
    second = client.post(
        "/files/bulk/rollback",
        headers=owner,
        json={"batch_id": batch_id, "confirmed": True},
    )
    assert second.status_code == 409
    assert second.json()["detail"] == "rollback_source_changed"
    assert (root / "uno.txt").read_bytes() == b"EDITED"
    assert not (root / "one.txt").exists()
    assert (root / "two.txt").read_bytes() == b"TWO"
