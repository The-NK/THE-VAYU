import os

import pytest

from vayu_engine.tools.file_ops import BulkFileOperationManager, FileOperationError


def preview(root, *pairs):
    manager = BulkFileOperationManager()
    plan = manager.preview_bulk(
        root,
        account_id="user",
        operations=[{"source": src, "destination": dst} for src, dst in pairs],
    )

    def apply():
        return manager.execute_bulk(
            root,
            account_id="user",
            plan_id=plan["plan_id"],
            approval_id=plan["approval_id"],
            expected_payload_hash=plan["payload_hash"],
        )

    return manager, plan, apply


@pytest.mark.parametrize(
    "target", ["CON.txt", "dir/LPT1", "name.", "A", "cafe\u0301", ".vayu_stage/x"]
)
def test_reject_ambiguous_targets(tmp_path, target):
    for name in ("a", "café"):
        (tmp_path / name).write_text(name)
    assert not preview(tmp_path, ("a", target))[1]["ready_to_execute"]


def test_preview_only(tmp_path):
    for name in "abc":
        (tmp_path / name).write_text(name)
    _, plan, _ = preview(tmp_path, ("a", "x"), ("b", "X"), ("c", "y"))
    assert not plan["ready_to_execute"]
    assert {p.name: p.read_text() for p in tmp_path.iterdir()} == {n: n for n in "abc"}


def test_symlink(tmp_path):
    root = tmp_path / "grant"
    root.mkdir()
    (root / "a").write_text("a")
    (root / "link").symlink_to(tmp_path, target_is_directory=True)
    assert not preview(root, ("a", "link/x"))[1]["ready_to_execute"]
    assert not (tmp_path / "x").exists()


def test_changed_source_and_rollback(tmp_path):
    source = tmp_path / "a"
    source.write_text("1")
    _, first, apply = preview(tmp_path, ("a", "b"))
    source.write_text("2")
    with pytest.raises(FileOperationError, match="source_changed"):
        apply()
    manager, second, apply = preview(tmp_path, ("a", "b"))
    assert first["payload_hash"] != second["payload_hash"]
    second["items"][0]["destination"] = "tampered"
    batch = apply()
    assert (tmp_path / "b").read_text() == "2"
    (tmp_path / "b").write_text("3")
    with pytest.raises(FileOperationError, match="rollback_source_changed"):
        manager.rollback_bulk(tmp_path, account_id="user", batch_id=batch["batch_id"])


def test_partial_swap_recovers(tmp_path, monkeypatch):
    for name in "abc":
        (tmp_path / name).write_text(name)
    _, _, apply = preview(tmp_path, ("a", "b"), ("b", "a"), ("c", "d"))
    link = os.link

    def deny_third(src, dst, **kwargs):
        if dst.name == "d":
            raise PermissionError
        link(src, dst, **kwargs)

    monkeypatch.setattr(os, "link", deny_third)
    with pytest.raises(FileOperationError, match="rolled_back:.*placed=2"):
        apply()
    assert {p.name: p.read_text() for p in tmp_path.iterdir()} == {n: n for n in "abc"}


def test_no_link_support_leaves_originals_in_place(tmp_path, monkeypatch):
    (tmp_path / "source").write_bytes(b"data")
    _, _, apply = preview(tmp_path, ("source", "target"))

    def unavailable(*args, **kwargs):
        raise OSError("Unsupported filesystem")

    monkeypatch.setattr(os, "link", unavailable)
    with pytest.raises(FileOperationError, match="rolled_back:.*staged=0"):
        apply()
    assert [p.name for p in tmp_path.iterdir()] == ["source"]
    assert (tmp_path / "source").read_bytes() == b"data"


def test_approval_expiration(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from vayu_engine.tools import file_ops

    clock = SimpleNamespace(monotonic=lambda: 10)
    monkeypatch.setattr(file_ops, "time", clock)
    (tmp_path / "a").write_bytes(b"unchanged")
    manager, _, apply = preview(tmp_path, ("a", "b"))
    clock.monotonic = lambda: 10 + manager.APPROVAL_TTL
    with pytest.raises(FileOperationError, match="approval_expired"):
        apply()
    assert (tmp_path / "a").read_bytes() == b"unchanged"
    assert not (tmp_path / "b").exists()


def test_restart_recovery(tmp_path):
    import subprocess
    import sys

    from cryptography.fernet import Fernet

    from vayu_engine.tools.file_ops import FileSecurityError

    key = Fernet.generate_key()
    original = {"a": b"alpha", "b": os.urandom(150000)}
    for name, data in original.items():
        (tmp_path / name).write_bytes(data)
    # Abrupt process exit between the two placements bypasses exception cleanup.
    code = """
import os,sys
from pathlib import Path
from cryptography.fernet import Fernet
from vayu_engine.tools.file_ops import BulkFileOperationManager
root = Path(sys.argv[1])
manager = BulkFileOperationManager(Fernet(sys.stdin.buffer.read()))
ops = [dict(source='a', destination='b'),dict(source='b', destination='a')]
plan = manager.preview_bulk(root, account_id='user',operations=ops)
link = os.link
def interrupt(src,dst,**kwargs):
    link(src,dst,**kwargs)
    if dst == root/'b':
        os._exit(37)
os.link = interrupt
manager.execute_bulk(root,account_id='user',plan_id=plan['plan_id'],
                     approval_id=plan['approval_id'],expected_payload_hash=plan['payload_hash'])
"""
    result = subprocess.run([sys.executable, "-c", code, str(tmp_path)], input=key, check=False)
    assert result.returncode == 37
    assert (tmp_path / "b").read_bytes() == original["a"]
    with pytest.raises(FileOperationError, match="invalid_journal"):
        BulkFileOperationManager().recover_interrupted(tmp_path, account_id="user")
    fresh = BulkFileOperationManager(Fernet(key))
    with pytest.raises(FileSecurityError):
        fresh.recover_interrupted(tmp_path, account_id="other")
    (tmp_path / "a").write_bytes(b"external")
    with pytest.raises(FileOperationError, match="recovery_destination_conflict"):
        fresh.recover_interrupted(tmp_path, account_id="user")
    assert (tmp_path / "a").read_bytes() == b"external"
    (tmp_path / "a").rename(tmp_path / "saved")
    assert fresh.recover_interrupted(tmp_path, account_id="user") == 2
    assert fresh.recover_interrupted(tmp_path, account_id="user") == 0
    for name, data in original.items():
        assert (tmp_path / name).read_bytes() == data
