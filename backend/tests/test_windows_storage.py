"""Stored bytes and reported paths must not depend on the host platform."""

from vayu_engine.sandbox.executor import SandboxExecutor


def _sandbox(tmp_path):
    return SandboxExecutor(tmp_path / "work", tmp_path / "trash", ())


def test_paths_are_reported_with_forward_slashes(tmp_path):
    box = _sandbox(tmp_path)
    assert box.write_file("notes/a.md", "body").data["path"] == "notes/a.md"
    assert box.list_files().data["files"] == ["notes/a.md"]
    assert box.read_file("notes/a.md").data["path"] == "notes/a.md"


def test_newlines_survive_write_and_undo(tmp_path):
    box = _sandbox(tmp_path)
    target = box.workspace_dir / "a.txt"
    target.write_bytes(b"old\r\nmixed\n")
    result = box.write_file("a.txt", "new\nline\r\n")
    assert target.read_bytes() == b"new\nline\r\n"
    result.reversal_fn()
    assert target.read_bytes() == b"old\r\nmixed\n"
