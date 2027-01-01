"""Bulk preview, collision, stale hash, and rollback checks for EXEC-211 through EXEC-216."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "H" * 36
USER_B_KEY = "I" * 36


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _grant_root(app, account_id: str) -> Path:
    root = app.state.vayu.config.data_dir / "file_grants" / hashlib.sha256(account_id.encode()).hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _directory_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def test_exec211_rename_preview_leaves_directory_digest_unchanged(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = _grant_root(app, "user_b")
    (root / "one.txt").write_text("ONE", encoding="utf-8")
    (root / "two.txt").write_text("TWO", encoding="utf-8")
    (root / "three.txt").write_text("THREE", encoding="utf-8")
    before = _directory_digest(root)
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={
            "operations": [
                {"op": "rename", "source": "one.txt", "destination": "uno.txt"},
                {"op": "rename", "source": "two.txt", "destination": "dos.txt"},
                {"op": "rename", "source": "three.txt", "destination": "tres.txt"},
            ]
        },
    ).json()
    assert preview["ready_to_execute"] is True
    assert preview["requires_approval"] is True
    assert _directory_digest(root) == before
    assert (root / "one.txt").read_text(encoding="utf-8") == "ONE"
    assert not (root / "uno.txt").exists()


def test_exec212_case_only_destinations_are_a_conflict(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = _grant_root(app, "user_b")
    (root / "one.txt").write_text("ONE", encoding="utf-8")
    (root / "two.txt").write_text("TWO", encoding="utf-8")
    before = _directory_digest(root)
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={
            "operations": [
                {"op": "rename", "source": "one.txt", "destination": "Report.txt"},
                {"op": "rename", "source": "two.txt", "destination": "report.txt"},
            ]
        },
    ).json()
    assert preview["ready_to_execute"] is False
    assert any(item["code"] == "duplicate_destination" for item in preview["conflicts"])
    assert _directory_digest(root) == before


def test_exec213_reserved_windows_name_is_refused(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = _grant_root(app, "user_b")
    (root / "one.txt").write_text("ONE", encoding="utf-8")
    refused = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "rename", "source": "one.txt", "destination": "CON"}]},
    )
    assert refused.status_code in {200, 403, 409, 422}
    if refused.status_code == 200:
        body = refused.json()
        assert body["ready_to_execute"] is False
        assert any("reserved" in item["detail"].lower() for item in body["conflicts"])
        executed = client.post(
            "/files/bulk/execute",
            headers=headers,
            json={
                "plan_id": body["plan_id"],
                "approval_id": body["approval_id"],
                "payload_hash": body["payload_hash"],
            },
        )
        assert executed.status_code in {403, 409}
    assert (root / "one.txt").read_text(encoding="utf-8") == "ONE"
    assert sorted(path.name for path in root.iterdir()) == ["one.txt"]


def test_exec214_move_through_symlink_writes_nothing_outside(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = _grant_root(app, "user_b")
    (root / "alpha.txt").write_text("ALPHA", encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("OUT", encoding="utf-8")
    (root / "escape").symlink_to(outside, target_is_directory=True)
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "move", "source": "alpha.txt", "destination": "escape/moved.txt"}]},
    )
    assert preview.status_code in {200, 403}
    if preview.status_code == 200:
        body = preview.json()
        assert body["ready_to_execute"] is False
        executed = client.post(
            "/files/bulk/execute",
            headers=headers,
            json={
                "plan_id": body["plan_id"],
                "approval_id": body["approval_id"],
                "payload_hash": body["payload_hash"],
            },
        )
        assert executed.status_code in {403, 409}
    assert (root / "alpha.txt").read_text(encoding="utf-8") == "ALPHA"
    assert not (outside / "moved.txt").exists()
    assert (outside / "keep.txt").read_text(encoding="utf-8") == "OUT"


def test_exec215_changed_source_rejects_the_stale_preview(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = _grant_root(app, "user_b")
    source = root / "one.txt"
    source.write_text("ONE", encoding="utf-8")
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "rename", "source": "one.txt", "destination": "uno.txt"}]},
    ).json()
    assert preview["ready_to_execute"] is True
    preview_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    source.write_text("CHANGED", encoding="utf-8")
    changed_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    assert changed_hash != preview_hash
    executed = client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert executed.status_code == 409
    assert executed.json()["detail"] == "source_changed_preview_again"
    assert source.read_text(encoding="utf-8") == "CHANGED"
    assert not (root / "uno.txt").exists()


def test_exec216_mid_batch_denial_records_rollback(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = _grant_root(app, "user_b")
    (root / "alpha.txt").write_text("ALPHA", encoding="utf-8")
    (root / "beta.txt").write_text("BETA", encoding="utf-8")
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={
            "operations": [
                {"op": "rename", "source": "alpha.txt", "destination": "one.txt"},
                {"op": "rename", "source": "beta.txt", "destination": "two.txt"},
            ]
        },
    ).json()
    real_link = __import__("os").link

    def deny_second(src, dst, **kwargs):
        if Path(dst).name == "two.txt":
            raise PermissionError("denied")
        return real_link(src, dst, **kwargs)

    monkeypatch.setattr("vayu_engine.tools.file_ops.os.link", deny_second)
    failed = client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert failed.status_code == 409
    detail = failed.json()["detail"]
    assert detail["status"] == "rolled_back"
    assert detail["placed"] >= 1
    assert detail["batch"]
    assert (root / "alpha.txt").read_text(encoding="utf-8") == "ALPHA"
    assert (root / "beta.txt").read_text(encoding="utf-8") == "BETA"
    assert not (root / "one.txt").exists()
    assert not (root / "two.txt").exists()
