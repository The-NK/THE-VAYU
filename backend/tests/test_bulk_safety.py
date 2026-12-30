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
