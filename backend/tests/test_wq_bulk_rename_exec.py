"""Ten-file rename preview, collision, and scope checks for WQ-305 through WQ-308."""

from __future__ import annotations

import hashlib
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "B" * 36
USER_B_KEY = "C" * 36


def _make(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    other = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_B_KEY}"}).json()["token"]
    }
    root = cfg.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return cfg, client, owner, other, root


def _seed(root: Path) -> dict[str, str]:
    hashes = {}
    for index in range(1, 11):
        name = f"file{index:02d}.txt"
        body = f"BODY-{index:02d}".encode("ascii")
        (root / name).write_bytes(body)
        hashes[name] = hashlib.sha256(body).hexdigest()
    return hashes


def _digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def test_wq305_selected_renames_keep_hashes_and_collisions_are_refused(tmp_path, monkeypatch):
    _cfg, client, owner, _other, root = _make(tmp_path, monkeypatch)
    hashes = _seed(root)
    collision = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "rename", "source": "file01.txt", "destination": "same.txt"},
                {"op": "rename", "source": "file02.txt", "destination": "same.txt"},
            ]
        },
    ).json()
    assert collision["ready_to_execute"] is False
    assert any(item["code"] == "duplicate_destination" for item in collision["conflicts"])
    assert (root / "file01.txt").read_bytes() == b"BODY-01"
    assert not (root / "same.txt").exists()
    selected = [
        {"op": "rename", "source": "file01.txt", "destination": "renamed01.txt"},
        {"op": "rename", "source": "file02.txt", "destination": "renamed02.txt"},
        {"op": "rename", "source": "file03.txt", "destination": "renamed03.txt"},
    ]
    preview = client.post("/files/bulk/preview", headers=owner, json={"operations": selected}).json()
    assert preview["ready_to_execute"] is True
    executed = client.post(
        "/files/bulk/execute",
        headers=owner,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert executed.status_code == 200, executed.text
    for index in range(1, 4):
        renamed = root / f"renamed{index:02d}.txt"
        assert renamed.is_file()
        assert hashlib.sha256(renamed.read_bytes()).hexdigest() == hashes[f"file{index:02d}.txt"]
        assert not (root / f"file{index:02d}.txt").exists()
    for index in range(4, 11):
        kept = root / f"file{index:02d}.txt"
        assert kept.is_file()
        assert hashlib.sha256(kept.read_bytes()).hexdigest() == hashes[f"file{index:02d}.txt"]


def test_wq306_rename_preview_changes_no_file(tmp_path, monkeypatch):
    _cfg, client, owner, _other, root = _make(tmp_path, monkeypatch)
    _seed(root)
    before = _digest(root)
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "rename", "source": "file01.txt", "destination": "renamed01.txt"},
                {"op": "rename", "source": "file02.txt", "destination": "same.txt"},
                {"op": "rename", "source": "file03.txt", "destination": "same.txt"},
            ]
        },
    ).json()
    assert preview["ready_to_execute"] is False
    assert preview["requires_approval"] is True
    assert _digest(root) == before
    assert not (root / "renamed01.txt").exists()
    assert (root / "file01.txt").read_bytes() == b"BODY-01"


def test_wq307_new_target_file_stops_the_rename_and_keeps_both(tmp_path, monkeypatch):
    _cfg, client, owner, _other, root = _make(tmp_path, monkeypatch)
    _seed(root)
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "file01.txt", "destination": "target.txt"}]},
    ).json()
    assert preview["ready_to_execute"] is True
    (root / "target.txt").write_bytes(b"ARRIVED")
    executed = client.post(
        "/files/bulk/execute",
        headers=owner,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert executed.status_code in {409, 422}
    assert (root / "file01.txt").read_bytes() == b"BODY-01"
    assert (root / "target.txt").read_bytes() == b"ARRIVED"


def test_wq308_rename_outside_the_root_or_through_a_symlink_is_denied(tmp_path, monkeypatch):
    cfg, client, owner, other, root = _make(tmp_path, monkeypatch)
    _seed(root)
    outside = cfg.data_dir / "outside.txt"
    outside.write_bytes(b"OUT")
    traversal = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "file01.txt", "destination": "../outside.txt"}]},
    )
    assert traversal.status_code in {200, 403, 422}
    if traversal.status_code == 200:
        assert traversal.json()["ready_to_execute"] is False
    escape = root / "escape"
    escape.symlink_to(cfg.data_dir, target_is_directory=True)
    linked = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "file02.txt", "destination": "escape/moved.txt"}]},
    )
    assert linked.status_code in {200, 403}
    if linked.status_code == 200:
        body = linked.json()
        assert body["ready_to_execute"] is False
        refused = client.post(
            "/files/bulk/execute",
            headers=owner,
            json={
                "plan_id": body["plan_id"],
                "approval_id": body["approval_id"],
                "payload_hash": body["payload_hash"],
            },
        )
        assert refused.status_code in {403, 409}
    foreign = client.post(
        "/files/bulk/preview",
        headers=other,
        json={"operations": [{"op": "rename", "source": "file01.txt", "destination": "stolen.txt"}]},
    )
    assert foreign.status_code in {200, 403, 404, 422}
    if foreign.status_code == 200:
        assert foreign.json()["ready_to_execute"] is False
    assert (root / "file01.txt").read_bytes() == b"BODY-01"
    assert (root / "file02.txt").read_bytes() == b"BODY-02"
    assert outside.read_bytes() == b"OUT"
    assert not (cfg.data_dir / "moved.txt").exists()
