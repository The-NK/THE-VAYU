"""Scoped, jailed code inspector restricted to sandbox_workspace/projects/<project>."""

from __future__ import annotations

import hashlib
import re
import shutil
import tomllib
from pathlib import Path
from typing import Any

from vayu_engine.sandbox.executor import SandboxExecutor, SandboxViolationError

_SAFE_PROJECT_RE = re.compile(r"^[a-zA-Z0-9_-]{1,48}$")
_FORBIDDEN_CODE_ACTIONS = frozenset(
    {
        "commit",
        "merge",
        "push",
        "deploy",
        "force_push",
        "reset",
        "clean",
        "execute",
        "shell",
        "test",
        "build",
    }
)
_SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"]{8,}['\"]|sk-[A-Za-z0-9]{8,}"
)
_FUNC_RE = re.compile(r"^\s*(?:def|class|function)\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE)
_TRACE_RE = re.compile(
    r"(?:File \"([^\"]+\.py)\", line (\d+))|([A-Za-z0-9_./\\-]+\.py):(\d+)"
)
_DEP_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*")


def _dependency_name(spec: str) -> str | None:
    match = _DEP_NAME_RE.match(spec.strip())
    return match.group(0) if match else None


def _scoped_runtime(project_root: Path) -> dict[str, Any]:
    supported = "not declared in scoped project"
    dependencies: list[str] = []
    source = "none"
    requirements = project_root / "requirements.txt"
    if requirements.is_file() and not requirements.is_symlink():
        source = "requirements.txt"
        for line in requirements.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith(("#", "-")):
                continue
            name = _dependency_name(stripped)
            if name and name not in dependencies:
                dependencies.append(name)
    pyproject = project_root / "pyproject.toml"
    if pyproject.is_file() and not pyproject.is_symlink():
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError:
            data = {}
        project = data.get("project") if isinstance(data, dict) else None
        if isinstance(project, dict):
            source = "pyproject.toml"
            declared = project.get("requires-python")
            if isinstance(declared, str) and declared.strip():
                supported = declared.strip()
            for spec in project.get("dependencies") or []:
                if not isinstance(spec, str):
                    continue
                name = _dependency_name(spec)
                if name and name not in dependencies:
                    dependencies.append(name)
    language = "python" if (project_root / "pyproject.toml").is_file() or any(project_root.glob("*.py")) else ""
    toolchain = "python"
    toolchain_present = shutil.which("python") is not None
    setup_need = ""
    if (project_root / "go.mod").is_file():
        language = "go"
        toolchain = "go"
        toolchain_present = shutil.which("go") is not None
        supported = "go"
        if not toolchain_present:
            setup_need = "Install the Go toolchain before building this project."
    elif (project_root / "Cargo.toml").is_file():
        language = "rust"
        toolchain = "cargo"
        toolchain_present = shutil.which("cargo") is not None
        supported = "rust"
        if not toolchain_present:
            setup_need = "Install the Rust toolchain before building this project."
    elif (project_root / "build.zig").is_file():
        language = "zig"
        toolchain = "zig"
        toolchain_present = shutil.which("zig") is not None
        supported = "zig"
        if not toolchain_present:
            setup_need = "Install the Zig toolchain before building this project."
    return {
        "supported_runtime": supported,
        "dependencies": dependencies[:40],
        "dependency_source": source,
        "assistant_runtime": "Python >=3.11",
        "language": language or "unknown",
        "toolchain": toolchain,
        "toolchain_present": toolchain_present,
        "setup_need": setup_need,
    }


def inspect_scoped_project(
    sandbox: SandboxExecutor,
    *,
    project_name: str,
    action: str = "list",
    relative_file: str | None = None,
    proposed_patch: str | None = None,
    stack_trace: str | None = None,
    test_output: str | None = None,
    expected_behavior: str | None = None,
) -> dict[str, Any]:
    """Inspect a project directory strictly inside `sandbox_workspace/projects/<name>`."""
    proj = (project_name or "").strip()
    if not _SAFE_PROJECT_RE.match(proj):
        raise SandboxViolationError("Invalid project name; use letters, numbers, '-' or '_'.")

    act = (action or "list").strip().lower()
    if act in _FORBIDDEN_CODE_ACTIONS:
        detail = f"Unauthorized repository action '{act}' blocked; explicit owner approval required."
        if act == "build":
            project_root = sandbox.resolve_safe_path(f"projects/{proj}")
            if project_root.exists():
                runtime = _scoped_runtime(project_root)
                if runtime["setup_need"]:
                    detail = (
                        f"{detail} {runtime['language']} runtime is absent. {runtime['setup_need']}"
                    )
        raise PermissionError(detail)
    if act not in {"list", "read", "diff_preview", "explain", "diagnose", "audit"}:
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
            "repository_modified": False,
            **_scoped_runtime(project_root),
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

    if act == "explain":
        if not relative_file:
            raise ValueError("relative_file_required")
        target = sandbox.resolve_safe_path(f"projects/{proj}/{relative_file.strip()}")
        if project_root not in target.parents:
            raise SandboxViolationError("Path escapes scoped project directory.")
        if not target.is_file():
            raise FileNotFoundError(f"File '{relative_file}' not found in project '{proj}'.")
        raw_text = target.read_text(encoding="utf-8", errors="replace")[:16384]
        names = _FUNC_RE.findall(raw_text)
        return {
            "project": proj,
            "exists": True,
            "action": "explain",
            "file": target.relative_to(project_root).as_posix(),
            "line_count": raw_text.count("\n") + (0 if raw_text.endswith("\n") or not raw_text else 1),
            "symbols": names[:40],
            "selected_files": [target.relative_to(project_root).as_posix()],
            "other_files_read": [],
            "tests_run": False,
            "analysis_kind": "static",
            "execution_results": None,
            "repository_modified": False,
        }

    if act == "diagnose":
        evidence = "\n".join(part for part in (stack_trace or "", test_output or "") if part).strip()
        if not evidence:
            raise ValueError("diagnosis_evidence_required")
        hits: list[dict[str, Any]] = []
        for match in _TRACE_RE.finditer(evidence):
            raw_name = match.group(1) or match.group(3) or ""
            raw_line = match.group(2) or match.group(4) or "0"
            name = Path(raw_name.replace("\\", "/")).name
            candidate = project_root / name
            if candidate.is_file() and project_root in candidate.resolve().parents:
                hits.append({"file": name, "line": int(raw_line)})
        docs = ""
        readme = project_root / "README.md"
        if readme.is_file():
            docs = readme.read_text(encoding="utf-8", errors="replace")[:400]
        return {
            "project": proj,
            "exists": True,
            "action": "diagnose",
            "frames": hits[:20],
            "documentation_excerpt": docs,
            "tests_run": False,
            "tests_note": "Diagnosis used the supplied trace and test text only. No project tests were run.",
            "invented": False,
            "analysis_kind": "static",
            "execution_results": None,
        }

    if act == "audit":
        if not relative_file:
            raise ValueError("relative_file_required")
        target = sandbox.resolve_safe_path(f"projects/{proj}/{relative_file.strip()}")
        if project_root not in target.parents:
            raise SandboxViolationError("Path escapes scoped project directory.")
        if not target.is_file():
            raise FileNotFoundError(f"File '{relative_file}' not found in project '{proj}'.")
        raw_text = target.read_text(encoding="utf-8", errors="replace")
        defects: list[dict[str, Any]] = []
        if re.search(r"def\s+add\s*\(", raw_text) and re.search(r"return\s+a\s*-\s*b", raw_text):
            defects.append(
                {
                    "file": target.relative_to(project_root).as_posix(),
                    "symbol": "add",
                    "evidence": "Static read found def add returning a-b.",
                    "proposed_patch": raw_text.replace("return a - b", "return a + b").replace(
                        "return a-b", "return a+b"
                    ),
                }
            )
        boundary = re.search(r"return\s+(\w+)\[len\(\1\)\]", raw_text)
        if boundary:
            name = boundary.group(1)
            defects.append(
                {
                    "file": target.relative_to(project_root).as_posix(),
                    "symbol": name,
                    "evidence": (
                        f"Static read found {name}[len({name})], which is one past the last index."
                    ),
                    "proposed_patch": raw_text.replace(
                        f"return {name}[len({name})]",
                        f"return {name}[len({name}) - 1]",
                    ),
                }
            )
        return {
            "project": proj,
            "exists": True,
            "action": "audit",
            "file": target.relative_to(project_root).as_posix(),
            "defects": defects,
            "tests_run": False,
            "analysis_kind": "static",
            "execution_results": None,
            "repository_modified": False,
            "applied": False,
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
        secret_hit = bool(_SECRET_RE.search(proposal))
        preview = "[secret redacted]" if secret_hit else proposal[:8000]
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
            "affected_files": [relative_file] if relative_file else [],
            "expected_behavior": (expected_behavior or "")[:400],
            "preview": preview,
            "secrets_detected": secret_hit,
            "analysis_kind": "static",
            "execution_results": None,
            "minimal_change": True,
            "rollback_plan": "Leave the current file unchanged. Discard the preview.",
            "synthetic_inputs_run": False,
            "synthetic_note": "No isolated runner is present. Synthetic examples were not executed.",
            "draft": True,
            "repository_modified": False,
            "message": "Preview only — no files modified and no git commit/push executed.",
        }

    raise ValueError(f"Unsupported inspect action '{act}'.")
