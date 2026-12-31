"""Scoped, jailed code inspector restricted to sandbox_workspace/projects/<project>."""

from __future__ import annotations

import hashlib
import re
from typing import Any

from vayu_engine.sandbox.executor import SandboxExecutor, SandboxViolationError

_SAFE_PROJECT_RE = re.compile(r"^[a-zA-Z0-9_-]{1,48}$")
_FORBIDDEN_CODE_ACTIONS = frozenset({"commit", "merge", "push", "deploy", "force_push", "execute"})


def inspect_scoped_project(
    sandbox: SandboxExecutor,
    *,
    project_name: str,
    action: str = "list",
    relative_file: str | None = None,
    proposed_patch: str | None = None,
) -> dict[str, Any]:
    """Inspect a project directory strictly inside `sandbox_workspace/projects/<name>`."""
    proj = (project_name or "").strip()
    if not _SAFE_PROJECT_RE.match(proj):
        raise SandboxViolationError("Invalid project name; use letters, numbers, '-' or '_'.")

    act = (action or "list").strip().lower()
    if act in _FORBIDDEN_CODE_ACTIONS:
        raise PermissionError(
            f"Unauthorized repository action '{act}' blocked; explicit owner approval required."
        )
    if act not in {"list", "read", "diff_preview"}:
        raise ValueError(f"Unsupported inspect action '{act}'.")

    project_root = sandbox.resolve_safe_path(f"projects/{proj}")
    if not project_root.exists():
        return {
            "project": proj,
            "exists": False,
            "files": [],
            "message": f"Scoped workspace 'projects/{proj}' does not exist yet.",
        }

    if act == "list":
        files: list[str] = []
        for item in sorted(project_root.rglob("*")):
            try:
                resolved = item.resolve()
                if project_root not in resolved.parents:
                    continue
                if item.is_file() and not item.is_symlink():
                    files.append(resolved.relative_to(project_root).as_posix())
            except OSError:
                continue
        return {
            "project": proj,
            "exists": True,
            "action": "list",
            "files": files[:100],
            "count": len(files),
            "requires_approval_for_writes": True,
        }

    if act == "read":
        if not relative_file:
            raise ValueError("relative_file_required")
        target = sandbox.resolve_safe_path(f"projects/{proj}/{relative_file.strip()}")
        if project_root not in target.parents:
            raise SandboxViolationError("Path escapes scoped project directory.")
        if not target.is_file():
            raise FileNotFoundError(f"File '{relative_file}' not found in project '{proj}'.")
        raw_text = target.read_text(encoding="utf-8", errors="replace")[:16384]
        return {
            "project": proj,
            "exists": True,
            "action": "read",
            "file": target.relative_to(project_root).as_posix(),
            "content": raw_text,
            "bytes": len(raw_text.encode("utf-8")),
        }

    if act == "diff_preview":
        current_sha = None
        current_text = None
        if relative_file:
            target = sandbox.resolve_safe_path(f"projects/{proj}/{relative_file.strip()}")
            if project_root not in target.parents:
                raise SandboxViolationError("Path escapes scoped project directory.")
            if not target.is_file():
                raise FileNotFoundError(f"File '{relative_file}' not found in project '{proj}'.")
            current_bytes = target.read_bytes()
            current_sha = hashlib.sha256(current_bytes).hexdigest()
            current_text = current_bytes.decode("utf-8", errors="replace")
        proposal = proposed_patch or ""
        return {
            "project": proj,
            "exists": True,
            "action": "diff_preview",
            "file": relative_file or "",
            "applied": False,
            "suggestion_only": True,
            "approval_required": True,
            "current_sha256": current_sha,
            "proposal_matches_current": bool(current_text is not None and proposal == current_text),
            "tests_run": False,
            "tests_note": "No project tests were run. Coding execution is not enabled.",
            "preview": proposal[:8000],
            "message": "Preview only — no files modified and no git commit/push executed.",
        }

    raise ValueError(f"Unsupported inspect action '{act}'.")
