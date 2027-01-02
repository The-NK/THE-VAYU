"""Move preview, scope denial, collision repeat, and rollback review checks."""

from __future__ import annotations

import hashlib
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "U" * 36
USER_KEY = "V" * 36


def _make(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    other = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    }
    root = cfg.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    (root / "src").mkdir()
    (root / "dst").mkdir()
    (root / "src" / "a.txt").write_bytes(b"MOVE-A")
    (root / "src" / "b.txt").write_bytes(b"MOVE-B")
    return cfg, client, owner, other, root


def _approve(client, headers, preview):
    return client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )


def test_wq314_move_preview_changes_no_file(tmp_path, monkeypatch):
    _cfg, client, owner, _other, root = _make(tmp_path, monkeypatch)
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "move", "source": "src/a.txt", "destination": "dst/a.txt"}]},
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["ready_to_execute"] is True
    assert body["requires_approval"] is True
    assert (root / "src" / "a.txt").read_bytes() == b"MOVE-A"
    assert not (root / "dst" / "a.txt").exists()


def test_wq316_move_outside_the_grant_is_denied(tmp_path, monkeypatch):
    cfg, client, owner, other, root = _make(tmp_path, monkeypatch)
    outside = cfg.data_dir / "outside.txt"
    outside.write_bytes(b"OUT")
    denied = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "move", "source": "src/a.txt", "destination": "../outside.txt"}]},
    )
    assert denied.status_code in {200, 403, 422}
    if denied.status_code == 200:
        assert denied.json()["ready_to_execute"] is False
    foreign = client.post(
        "/files/bulk/preview",
        headers=other,
        json={"operations": [{"op": "move", "source": "src/a.txt", "destination": "dst/stolen.txt"}]},
    )
    assert foreign.status_code in {200, 403, 404, 422}
    if foreign.status_code == 200:
        assert foreign.json()["ready_to_execute"] is False
    assert (root / "src" / "a.txt").read_bytes() == b"MOVE-A"
    assert outside.read_bytes() == b"OUT"
    assert not (root / "dst" / "stolen.txt").exists()


def test_wq311_repeat_after_a_collision_still_moves_the_clear_file(tmp_path, monkeypatch):
    _cfg, client, owner, _other, root = _make(tmp_path, monkeypatch)
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "src/a.txt", "destination": "dst/target.txt"}]},
    ).json()
    (root / "dst" / "target.txt").write_bytes(b"ARRIVED")
    blocked = _approve(client, owner, preview)
    assert blocked.status_code in {409, 422}
    assert (root / "src" / "a.txt").read_bytes() == b"MOVE-A"
    assert (root / "dst" / "target.txt").read_bytes() == b"ARRIVED"
    (root / "dst" / "target.txt").unlink()
    fresh = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "src/a.txt", "destination": "dst/target.txt"}]},
    )
    assert fresh.status_code == 200, fresh.text
    moved = _approve(client, owner, fresh.json())
    assert moved.status_code == 200, moved.text
    assert (root / "dst" / "target.txt").read_bytes() == b"MOVE-A"
    assert hashlib.sha256((root / "dst" / "target.txt").read_bytes()).hexdigest() == hashlib.sha256(b"MOVE-A").hexdigest()
    assert not (root / "src" / "a.txt").exists()
    assert (root / "src" / "b.txt").read_bytes() == b"MOVE-B"


def test_wq321_rollback_after_review_preserves_the_conflicting_edit(tmp_path, monkeypatch):
    _cfg, client, owner, _other, root = _make(tmp_path, monkeypatch)
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "rename", "source": "src/a.txt", "destination": "dst/a.txt"},
                {"op": "rename", "source": "src/b.txt", "destination": "dst/b.txt"},
            ]
        },
    ).json()
    executed = _approve(client, owner, preview)
    assert executed.status_code == 200, executed.text
    batch_id = executed.json()["batch_id"]
    (root / "dst" / "a.txt").write_bytes(b"EDITED")
    review = client.post(
        "/files/bulk/rollback/preview",
        headers=owner,
        json={"batch_id": batch_id},
    )
    assert review.status_code == 200, review.text
    assert review.json()["mutated"] is False
    assert (root / "dst" / "a.txt").read_bytes() == b"EDITED"
    rolled = client.post(
        "/files/bulk/rollback",
        headers=owner,
        json={"batch_id": batch_id, "confirmed": True},
    )
    assert rolled.status_code == 200, rolled.text
    assert rolled.json()["status"] == "partial"
    assert (root / "dst" / "a.txt").read_bytes() == b"EDITED"
    assert not (root / "src" / "a.txt").exists()
    assert (root / "src" / "b.txt").read_bytes() == b"MOVE-B"
    assert hashlib.sha256((root / "src" / "b.txt").read_bytes()).hexdigest() == hashlib.sha256(b"MOVE-B").hexdigest()
