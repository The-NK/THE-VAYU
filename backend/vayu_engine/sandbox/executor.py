"""Sandboxed Execution Environment for Vayu.

Security invariants:
- All filesystem operations are confined strictly within `workspace_dir`.
  Path traversal (`../`), absolute external paths, and symlinks pointing
  outside the jail raise `SandboxViolationError`.
- Deletions stage files inside `trash_dir` so actions remain reversible.
- Network requests/browser navigation are checked against `allowed_hosts`.
- Transient I/O failures are retried gracefully with bounded attempts.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar
from urllib.parse import urlparse

T = TypeVar("T")


class SandboxViolationError(PermissionError):
    """Raised when an action attempts to escape sandbox boundaries."""


@dataclass
class SandboxResult:
    success: bool
    message: str
    reversible: bool = False
    reversal_fn: Callable[[], str] | None = None
    data: dict[str, object] | None = None


class SandboxExecutor:
    """Enforces filesystem, network, and execution isolation."""

    def __init__(
        self,
        workspace_dir: Path,
        trash_dir: Path,
        allowed_hosts: tuple[str, ...],
        max_retries: int = 2,
    ) -> None:
        self.workspace_dir = workspace_dir.resolve()
        self.trash_dir = trash_dir.resolve()
        self.allowed_hosts = tuple(h.lower() for h in allowed_hosts)
        self.max_retries = max_retries

        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.trash_dir.mkdir(parents=True, exist_ok=True)

    def resolve_safe_path(self, relative_path: str) -> Path:
        """Resolve a path strictly inside `workspace_dir`."""
        cleaned = relative_path.strip()
        if not cleaned:
            raise SandboxViolationError("Path cannot be empty.")

        candidate = Path(cleaned)
        if candidate.is_absolute():
            # Only permit absolute paths that already live inside workspace_dir
            resolved = candidate.resolve()
        else:
            resolved = (self.workspace_dir / candidate).resolve()

        if resolved != self.workspace_dir and self.workspace_dir not in resolved.parents:
            raise SandboxViolationError(
                f"Access outside sandbox workspace is blocked: '{relative_path}'"
            )
        return resolved

    def validate_url(self, raw_url: str) -> str:
        """Verify URL scheme and host against sandbox network allowlist."""
        parsed = urlparse(raw_url.strip())
        if parsed.scheme not in {"https", "http"}:
            raise SandboxViolationError(
                f"Unsupported URL scheme '{parsed.scheme}'. Only HTTP/HTTPS allowed."
            )
        hostname = (parsed.hostname or "").lower()
        if not hostname:
            raise SandboxViolationError("URL must specify a valid hostname.")

        if not any(
            hostname == allowed or hostname.endswith(f".{allowed}")
            for allowed in self.allowed_hosts
        ):
            raise SandboxViolationError(
                f"Host '{hostname}' is not in Vayu's sandbox network allowlist."
            )
        return raw_url.strip()

    def list_files(self, relative_dir: str = ".") -> SandboxResult:
        """List files strictly inside the authorized sandbox workspace."""
        target_dir = self.resolve_safe_path(relative_dir)
        if not target_dir.is_dir():
            return SandboxResult(success=False, message=f"Directory '{relative_dir}' not found.")
        entries: list[str] = []
        for item in sorted(target_dir.rglob("*")):
            try:
                resolved = item.resolve()
                if resolved != self.workspace_dir and self.workspace_dir not in resolved.parents:
                    continue
                if item.is_file() and not item.is_symlink():
                    entries.append(item.relative_to(self.workspace_dir).as_posix())
            except OSError:
                continue
        summary = (
            "Sandbox files: " + ", ".join(entries[:30])
            if entries
            else "No files in the sandbox workspace yet."
        )
        return SandboxResult(
            success=True,
            message=summary,
            reversible=False,
            data={"files": entries[:100], "count": len(entries)},
        )

    def read_file(self, relative_path: str, max_bytes: int = 8192) -> SandboxResult:
        """Read a sandbox file after strict real-path and symlink escape checks."""
        raw_candidate = (
            Path(relative_path.strip())
            if Path(relative_path.strip()).is_absolute()
            else self.workspace_dir / relative_path.strip()
        )
        if raw_candidate.is_symlink():
            target = self.resolve_safe_path(relative_path)
            if target != self.workspace_dir and self.workspace_dir not in target.parents:
                raise SandboxViolationError("Symlink escape blocked.")
        target = self.resolve_safe_path(relative_path)
        if not target.is_file():
            return SandboxResult(success=False, message=f"File '{relative_path}' not found.")
        content = target.read_text(encoding="utf-8", errors="replace")[:max_bytes]
        return SandboxResult(
            success=True,
            message=f"Read '{relative_path}' ({len(content)} chars).",
            reversible=False,
            data={"path": target.relative_to(self.workspace_dir).as_posix(), "content": content},
        )

    def write_file(self, relative_path: str, content: str) -> SandboxResult:
        target = self.resolve_safe_path(relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        existed = target.exists()
        previous = target.read_bytes() if existed else None
        # Bytes keep the content hash stable. Text mode rewrites newlines on Windows.
        written = content.encode("utf-8")
        fd, tmp_name = tempfile.mkstemp(prefix=f"{target.name}.", suffix=".tmp", dir=target.parent)
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(written)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp_path, target)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

        def undo() -> str:
            if (
                self.resolve_safe_path(relative_path) != target
                or not target.is_file()
                or target.read_bytes() != written
            ):
                raise ValueError("File changed since this action.")
            if previous is not None:
                target.write_bytes(previous)
                return f"Restored previous contents of '{relative_path}'."
            if target.exists():
                target.unlink()
            return f"Removed newly created file '{relative_path}'."

        return SandboxResult(
            success=True,
            message=f"Saved '{relative_path}' inside sandbox workspace.",
            reversible=True,
            reversal_fn=undo,
            data={"path": target.relative_to(self.workspace_dir).as_posix()},
        )

    def move_file(self, source_rel: str, dest_rel: str) -> SandboxResult:
        src = self.resolve_safe_path(source_rel)
        dst = self.resolve_safe_path(dest_rel)
        if not src.exists():
            return SandboxResult(
                success=False,
                message=f"Could not find '{source_rel}' in workspace.",
            )
        if dst.exists() or not src.is_file():
            raise SandboxViolationError("Move requires a file and unused destination.")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))

        def undo() -> str:
            if src.exists() or not dst.is_file():
                raise ValueError("Cannot undo move safely.")
            if dst.exists():
                src.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dst), str(src))
            return f"Moved '{dest_rel}' back to '{source_rel}'."

        return SandboxResult(
            success=True,
            message=f"Moved '{source_rel}' to '{dest_rel}'.",
            reversible=True,
            reversal_fn=undo,
            data={
                "source": source_rel,
                "destination": dest_rel,
            },
        )

    def soft_delete_file(self, relative_path: str) -> SandboxResult:
        """Stage deletion inside sandbox trash instead of permanent unlink."""
        target = self.resolve_safe_path(relative_path)
        if not target.is_file():
            return SandboxResult(
                success=False,
                message=f"File '{relative_path}' does not exist.",
            )

        trash_name = f"{uuid.uuid4().hex[:8]}_{target.name}"
        trash_path = (self.trash_dir / trash_name).resolve()
        shutil.move(str(target), str(trash_path))

        def undo() -> str:
            if (
                target.exists()
                or not trash_path.is_file()
                or self.resolve_safe_path(relative_path) != target
            ):
                raise ValueError("Cannot restore safely.")
            if trash_path.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(trash_path), str(target))
            return f"Restored '{relative_path}' from sandbox trash."

        return SandboxResult(
            success=True,
            message=f"Moved '{relative_path}' to sandbox trash (reversible).",
            reversible=True,
            reversal_fn=undo,
            data={"trash_item": trash_name},
        )

    def execute_with_retry(self, fn: Callable[[], T]) -> T:
        """Retry transient runtime failures with short exponential backoff."""
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                return fn()
            except SandboxViolationError:
                raise
            except OSError as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(0.02 * (attempt + 1))
        assert last_exc is not None
        raise last_exc
