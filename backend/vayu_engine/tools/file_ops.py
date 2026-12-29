"""Authorized bulk file listing, preview, collision detection, transactional rename/move, and rollback.

Security invariants:
- Strictly jailed under an explicitly authorized root directory (symlinks escaping root blocked).
- Metadata-only listing (never reads file contents or scans for credentials).
- Sensitive credential/key/state filenames are hard-blocked from listing and mutation.
- Preview produces a canonical SHA-256 payload_hash and single-use approval_id.
- Execute verifies account ownership, single-use approval, exact payload_hash, and fresh conflicts,
  then performs two-phase temporary staging (supports safe swaps like a<->b and auto-rollback on failure).
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any


class FileOperationError(ValueError):
    """Raised on validation, approval, conflict, or jail errors in bulk file ops."""


class FileSecurityError(PermissionError):
    """Raised when a path escapes the authorized root or targets a sensitive file."""


_SENSITIVE_NAME_PATTERNS = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.jks",
    "*.keystore",
    "id_rsa*",
    "id_ed25519*",
    "id_ecdsa*",
    "owner_credentials.enc",
    "state_checkpoint.enc",
    "vayu_state.db*",
    "memory.db*",
    "credentials.json",
    "secrets.json",
)


def _is_sensitive_rel(rel_posix: str) -> bool:
    parts = PurePosixPath(rel_posix).parts
    if any(p in {".git", ".ssh", ".aws", ".gnupg"} for p in parts):
        return True
    name = parts[-1].lower() if parts else ""
    return any(fnmatch.fnmatch(name, pat) for pat in _SENSITIVE_NAME_PATTERNS)


def _normalize_rel(raw_path: str) -> str:
    cleaned = (raw_path or "").strip().replace("\\", "/")
    if not cleaned or cleaned.startswith("/") or "\x00" in cleaned:
        raise FileSecurityError(f"Invalid relative path '{raw_path}'.")
    if len(cleaned) >= 2 and cleaned[1] == ":":
        raise FileSecurityError(f"Drive-letter path rejected '{raw_path}'.")
    parts = [p for p in cleaned.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        raise FileSecurityError(f"Path traversal blocked for '{raw_path}'.")
    return "/".join(parts)


def _resolve_in_jail(root: Path, rel_posix: str) -> Path:
    base = root.resolve()
    candidate = base / rel_posix
    # Check symlink escape on existing components
    cur = base
    for part in PurePosixPath(rel_posix).parts:
        cur = cur / part
        if cur.is_symlink():
            target = cur.resolve()
            if not target.is_relative_to(base):
                raise FileSecurityError(f"Symlink escapes authorized root: '{rel_posix}'.")
    resolved = candidate.resolve()
    if not resolved.is_relative_to(base) or resolved == base:
        raise FileSecurityError(f"Path escapes authorized root: '{rel_posix}'.")
    return resolved


def _file_id(rel_posix: str) -> str:
    return "f_" + hashlib.sha256(rel_posix.encode("utf-8")).hexdigest()[:12]


def list_authorized_files(
    root: Path,
    *,
    pattern: str = "*",
    max_items: int = 200,
) -> dict[str, Any]:
    """Return metadata-only listing of authorized files without reading contents."""
    base = root.resolve()
    base.mkdir(parents=True, exist_ok=True)
    cap = max(1, min(int(max_items), 500))
    pat = (pattern or "*").strip()
    items: list[dict[str, Any]] = []
    skipped_sensitive = 0
    skipped_symlinks = 0

    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        # Prune sensitive/hidden repo directories in place
        dirnames[:] = sorted(d for d in dirnames if d not in {".git", ".ssh", ".aws", ".gnupg", ".vayu_stage"})
        for fname in sorted(filenames):
            full = Path(dirpath) / fname
            if full.is_symlink():
                skipped_symlinks += 1
                continue
            rel = full.relative_to(base).as_posix()
            if _is_sensitive_rel(rel):
                skipped_sensitive += 1
                continue
            if not (fnmatch.fnmatch(fname, pat) or fnmatch.fnmatch(rel, pat)):
                continue
            try:
                st = full.stat()
            except OSError:
                continue
            items.append(
                {
                    "file_id": _file_id(rel),
                    "relpath": rel,
                    "name": fname,
                    "size_bytes": st.st_size,
                    "modified_at": datetime.fromtimestamp(st.st_mtime, tz=UTC).isoformat(),
                }
            )
            if len(items) >= cap:
                break
        if len(items) >= cap:
            break

    return {
        "root_label": base.name,
        "count": len(items),
        "truncated": len(items) >= cap,
        "skipped_sensitive": skipped_sensitive,
        "skipped_symlinks": skipped_symlinks,
        "metadata_only": True,
        "items": items,
    }


def _canonical_payload_hash(items: list[dict[str, Any]]) -> str:
    canonical = json.dumps(
        [{"op": i["op"], "source": i["source"], "destination": i["destination"]} for i in items],
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class BulkFileOperationManager:
    """Preview, approval-bound two-phase transactional execution, and rollback for bulk rename/move."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._plans: dict[str, dict[str, Any]] = {}
        self._batches: dict[str, dict[str, Any]] = {}

    def preview_bulk(
        self,
        root: Path,
        *,
        account_id: str,
        operations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if not operations or not isinstance(operations, list):
            raise FileOperationError("operations_required")
        if len(operations) > 100:
            raise FileOperationError("too_many_operations_max_100")

        base = root.resolve()
        base.mkdir(parents=True, exist_ok=True)
        normalized_items: list[dict[str, Any]] = []
        conflicts: list[dict[str, Any]] = []
        dest_seen: dict[str, int] = {}
        src_set: set[str] = set()

        # First pass: normalize & check per-item security/existence
        raw_pairs: list[tuple[int, str, str, str]] = []
        for idx, raw in enumerate(operations):
            if not isinstance(raw, dict):
                raise FileOperationError(f"operation_{idx}_must_be_object")
            op = str(raw.get("op") or "rename").strip().lower()
            if op not in {"rename", "move"}:
                raise FileOperationError(f"unsupported_op:{op}")
            raw_src = str(raw.get("source") or "")
            raw_dst = str(raw.get("destination") or "")
            try:
                src = _normalize_rel(raw_src)
                dst = _normalize_rel(raw_dst)
            except FileSecurityError as exc:
                conflicts.append({"index": idx, "code": "path_escape", "source": raw_src, "destination": raw_dst, "detail": str(exc)})
                normalized_items.append({"index": idx, "op": op, "source": raw_src, "destination": raw_dst, "ok": False})
                continue

            if _is_sensitive_rel(src) or _is_sensitive_rel(dst):
                conflicts.append(
                    {
                        "index": idx,
                        "code": "sensitive_file_blocked",
                        "source": src,
                        "destination": dst,
                        "detail": "Sensitive credential or state files cannot be renamed or moved.",
                    }
                )
                normalized_items.append({"index": idx, "op": op, "source": src, "destination": dst, "ok": False})
                continue

            try:
                src_abs = _resolve_in_jail(base, src)
                dst_abs = _resolve_in_jail(base, dst)
            except FileSecurityError as exc:
                conflicts.append({"index": idx, "code": "path_escape", "source": src, "destination": dst, "detail": str(exc)})
                normalized_items.append({"index": idx, "op": op, "source": src, "destination": dst, "ok": False})
                continue

            if src == dst:
                conflicts.append({"index": idx, "code": "noop", "source": src, "destination": dst, "detail": "Source and destination are identical."})
            if not src_abs.exists() or not src_abs.is_file():
                conflicts.append({"index": idx, "code": "missing_source", "source": src, "destination": dst, "detail": "Source file does not exist."})
            elif src in src_set:
                conflicts.append({"index": idx, "code": "duplicate_source", "source": src, "destination": dst, "detail": "Source file listed more than once."})
            src_set.add(src)
            dest_seen[dst] = dest_seen.get(dst, 0) + 1
            raw_pairs.append((idx, op, src, dst))
            normalized_items.append(
                {
                    "index": idx,
                    "op": op,
                    "source": src,
                    "destination": dst,
                    "file_id": _file_id(src),
                    "ok": True,
                }
            )
            # Check destination collision later (after full src_set known, so safe swaps a<->b are allowed)
            _ = dst_abs

        # Second pass: duplicate destinations & existing file collisions (excluding sources being vacated in same batch)
        for idx, op, src, dst in raw_pairs:
            if dest_seen.get(dst, 0) > 1:
                conflicts.append(
                    {
                        "index": idx,
                        "code": "duplicate_destination",
                        "source": src,
                        "destination": dst,
                        "detail": "Multiple operations target the same destination path.",
                    }
                )
            else:
                dst_abs = _resolve_in_jail(base, dst)
                if dst_abs.exists() and dst not in src_set:
                    conflicts.append(
                        {
                            "index": idx,
                            "code": "destination_exists",
                            "source": src,
                            "destination": dst,
                            "detail": "Destination already exists and is not being moved in this batch.",
                        }
                    )

        bad_indices = {c["index"] for c in conflicts}
        for item in normalized_items:
            if item["index"] in bad_indices:
                item["ok"] = False

        payload_hash = _canonical_payload_hash(normalized_items)
        plan_id = f"fplan_{uuid.uuid4().hex[:10]}"
        approval_id = f"fapr_{uuid.uuid4().hex[:12]}"
        ready = len(conflicts) == 0 and len(normalized_items) > 0

        plan = {
            "plan_id": plan_id,
            "approval_id": approval_id,
            "account_id": account_id,
            "root": str(base),
            "items": normalized_items,
            "conflicts": conflicts,
            "payload_hash": payload_hash,
            "ready_to_execute": ready,
            "requires_approval": True,
            "consumed": False,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._plans[plan_id] = plan

        return {
            "plan_id": plan_id,
            "approval_id": approval_id,
            "payload_hash": payload_hash,
            "operation_count": len(normalized_items),
            "ready_to_execute": ready,
            "requires_approval": True,
            "conflicts": conflicts,
            "items": normalized_items,
            "created_at": plan["created_at"],
        }

    def _run_two_phase_moves(self, base: Path, pairs: list[tuple[str, str]]) -> None:
        """Execute moves via temp staging so swaps (a<->b) succeed and errors roll back cleanly."""
        stage_dir = base / ".vayu_stage" / uuid.uuid4().hex[:10]
        stage_dir.mkdir(parents=True, exist_ok=True)
        staged: list[tuple[Path, Path, Path]] = []  # (orig_src, stage_path, final_dst)
        placed: list[tuple[Path, Path]] = []  # (orig_src, final_dst)

        try:
            # Phase 1: move every source to a unique staging path
            for i, (src_rel, dst_rel) in enumerate(pairs):
                src_abs = _resolve_in_jail(base, src_rel)
                dst_abs = _resolve_in_jail(base, dst_rel)
                stage_path = stage_dir / f"{i}.part"
                os.replace(src_abs, stage_path)
                staged.append((src_abs, stage_path, dst_abs))

            # Phase 2: move every staged file to its final destination
            for orig_src, stage_path, dst_abs in staged:
                dst_abs.parent.mkdir(parents=True, exist_ok=True)
                os.replace(stage_path, dst_abs)
                placed.append((orig_src, dst_abs))
        except OSError as exc:
            # Best-effort atomic rollback of already-placed and staged files
            for orig_src, dst_abs in reversed(placed):
                try:
                    orig_src.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(dst_abs, orig_src)
                except OSError:
                    pass
            for orig_src, stage_path, _dst_abs in reversed(staged):
                if stage_path.exists():
                    try:
                        orig_src.parent.mkdir(parents=True, exist_ok=True)
                        os.replace(stage_path, orig_src)
                    except OSError:
                        pass
            raise FileOperationError(f"transactional_move_failed_rolled_back:{type(exc).__name__}") from exc
        finally:
            try:
                if stage_dir.exists():
                    stage_dir.rmdir()
                parent_stage = base / ".vayu_stage"
                if parent_stage.exists() and not any(parent_stage.iterdir()):
                    parent_stage.rmdir()
            except OSError:
                pass

    def execute_bulk(
        self,
        root: Path,
        *,
        account_id: str,
        plan_id: str,
        approval_id: str,
        expected_payload_hash: str,
    ) -> dict[str, Any]:
        with self._lock:
            plan = self._plans.get(plan_id)
            if not plan:
                raise KeyError("plan_not_found")
            if plan["account_id"] != account_id:
                raise PermissionError("forbidden")
            if plan["consumed"]:
                raise FileOperationError("approval_already_consumed")
            if plan["approval_id"] != approval_id:
                raise PermissionError("invalid_approval_id")
            if plan["payload_hash"] != expected_payload_hash:
                raise FileOperationError("payload_hash_mismatch")
            if not plan["ready_to_execute"]:
                raise FileOperationError("plan_has_conflicts")
            plan["consumed"] = True
            items = list(plan["items"])

        base = root.resolve()
        if str(base) != plan["root"]:
            raise FileSecurityError("authorized_root_mismatch")

        # Fresh pre-mutation re-check
        pairs: list[tuple[str, str]] = []
        src_set = {it["source"] for it in items}
        for it in items:
            src_abs = _resolve_in_jail(base, it["source"])
            dst_abs = _resolve_in_jail(base, it["destination"])
            if not src_abs.exists() or not src_abs.is_file():
                raise FileOperationError(f"source_missing_at_execute:{it['source']}")
            if dst_abs.exists() and it["destination"] not in src_set:
                raise FileOperationError(f"destination_collision_at_execute:{it['destination']}")
            pairs.append((it["source"], it["destination"]))

        self._run_two_phase_moves(base, pairs)

        batch_id = f"fbatch_{uuid.uuid4().hex[:10]}"
        batch = {
            "batch_id": batch_id,
            "plan_id": plan_id,
            "account_id": account_id,
            "root": str(base),
            "pairs": pairs,
            "rolled_back": False,
            "executed_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._batches[batch_id] = batch

        return {
            "batch_id": batch_id,
            "plan_id": plan_id,
            "status": "completed",
            "moved_count": len(pairs),
            "operations": [{"source": s, "destination": d} for s, d in pairs],
            "reversible": True,
            "executed_at": batch["executed_at"],
        }

    def rollback_bulk(
        self,
        root: Path,
        *,
        account_id: str,
        batch_id: str,
    ) -> dict[str, Any]:
        with self._lock:
            batch = self._batches.get(batch_id)
            if not batch:
                raise KeyError("batch_not_found")
            if batch["account_id"] != account_id:
                raise PermissionError("forbidden")
            if batch["rolled_back"]:
                raise FileOperationError("batch_already_rolled_back")
            pairs = list(batch["pairs"])

        base = root.resolve()
        if str(base) != batch["root"]:
            raise FileSecurityError("authorized_root_mismatch")

        reverse_pairs = [(dst, src) for src, dst in reversed(pairs)]
        dst_set = {s for s, _d in reverse_pairs}
        for cur_src, orig_dst in reverse_pairs:
            cur_abs = _resolve_in_jail(base, cur_src)
            orig_abs = _resolve_in_jail(base, orig_dst)
            if not cur_abs.exists():
                raise FileOperationError(f"rollback_source_missing:{cur_src}")
            if orig_abs.exists() and orig_dst not in dst_set:
                raise FileOperationError(f"rollback_destination_collision:{orig_dst}")

        self._run_two_phase_moves(base, reverse_pairs)
        with self._lock:
            batch["rolled_back"] = True

        return {
            "batch_id": batch_id,
            "status": "rolled_back",
            "restored_count": len(reverse_pairs),
            "operations": [{"source": s, "destination": d} for s, d in reverse_pairs],
            "rolled_back_at": datetime.now(UTC).isoformat(),
        }
