"""Authorized bulk file listing, preview, collision detection, transactional rename/move/copy, and rollback.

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
import time
import unicodedata
import uuid
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from cryptography.fernet import Fernet, InvalidToken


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
    if any(p.casefold() in {".git", ".ssh", ".aws", ".gnupg", ".vayu_stage", ".vayu_batches"} for p in parts):
        return True
    name = parts[-1].lower() if parts else ""
    return any(fnmatch.fnmatch(name, pat) for pat in _SENSITIVE_NAME_PATTERNS)


def _normalize_rel(raw_path: str) -> str:
    cleaned = (raw_path or "").replace("\\", "/")
    if not cleaned or cleaned.startswith("/") or "\x00" in cleaned:
        raise FileSecurityError(f"Invalid relative path '{raw_path}'.")
    if len(cleaned) >= 2 and cleaned[1] == ":":
        raise FileSecurityError(f"Drive-letter path rejected '{raw_path}'.")
    parts = [p for p in cleaned.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        raise FileSecurityError(f"Path traversal blocked for '{raw_path}'.")
    for part in parts:
        if (
            part.endswith((" ", "."))
            or PureWindowsPath(part).is_reserved()
            or any(c in '<>:"|?*' or ord(c) < 32 for c in part)
        ):
            raise FileSecurityError("Invalid or reserved filename")
    return "/".join(parts)


def _key(name: str) -> str:
    return unicodedata.normalize("NFC", name.casefold())


def _digest(path: Path) -> str:
    try:
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError as exc:
        raise FileOperationError("file_unreadable") from exc


def _resolve_in_jail(root: Path, rel_posix: str) -> Path:
    base = root.resolve()
    candidate = base / rel_posix
    # Check symlink escape on existing components
    cur = base
    for part in PurePosixPath(rel_posix).parts:
        cur = cur / part
        if cur.is_symlink() or getattr(cur, "is_junction", lambda: False)():
            raise FileSecurityError("Linked paths are not authorized")
        if cur.parent.is_dir() and any(
            child.name != part and _key(child.name) == _key(part) for child in cur.parent.iterdir()
        ):
            raise FileSecurityError("Case or Unicode filename collision")
    resolved = candidate.resolve()
    if not resolved.is_relative_to(base) or resolved == base:
        raise FileSecurityError(f"Path escapes authorized root: '{rel_posix}'.")
    return resolved


def _id_store_path(base: Path) -> Path:
    return base.parent / f"{base.name}.file_ids.json"


def _load_ids(base: Path) -> dict[str, str]:
    path = _id_store_path(base)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {str(key): str(value) for key, value in dict(data).items()}


def _save_ids(base: Path, mapping: dict[str, str]) -> None:
    _id_store_path(base).write_text(json.dumps(mapping, sort_keys=True), encoding="utf-8")


def stable_file_id(base: Path, rel_posix: str) -> str:
    mapping = _load_ids(base)
    current = mapping.get(rel_posix)
    if current:
        return current
    assigned = "f_" + uuid.uuid4().hex[:12]
    mapping[rel_posix] = assigned
    _save_ids(base, mapping)
    return assigned


def resolve_file_id(root: Path, file_id: str) -> str:
    base = root.resolve()
    mapping = _load_ids(base)
    for rel, stored in mapping.items():
        if stored == file_id:
            target = base / rel
            if target.is_file():
                return rel
            raise FileOperationError("file_id_path_missing")
    raise FileOperationError("file_id_unknown")


def remember_file_moves(base: Path, pairs: list[tuple[str, str]]) -> None:
    mapping = _load_ids(base)
    moved = {src: mapping.pop(src) for src, _dst in pairs if src in mapping}
    for src, dst in pairs:
        file_id = moved.get(src) or mapping.get(dst) or ("f_" + uuid.uuid4().hex[:12])
        mapping[dst] = file_id
    _save_ids(base, mapping)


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
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d.casefold() not in {".git", ".ssh", ".aws", ".gnupg", ".vayu_stage", ".vayu_batches"}
        )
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
                    "file_id": stable_file_id(base, rel),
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
        items,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class BulkFileOperationManager:
    """Preview, approval-bound execution, and rollback for bulk rename, move, and copy."""

    APPROVAL_TTL = 300

    def __init__(self, cipher: Fernet | None = None) -> None:
        self._cipher = cipher or Fernet(Fernet.generate_key())
        self._lock = threading.RLock()
        self._mutation_lock = threading.RLock()
        self._plans: dict[str, dict[str, Any]] = {}
        self._batches: dict[str, dict[str, Any]] = {}
        self._running: set[str] = set()
        self._cancel_requested: set[str] = set()
        self._cancelled_pairs: list[tuple[str, str]] = []
        self._pending_pairs: list[tuple[str, str]] = []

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
        copy_sources: set[str] = set()

        # First pass: normalize & check per-item security/existence
        raw_pairs: list[tuple[int, str, str, str]] = []
        for idx, raw in enumerate(operations):
            if not isinstance(raw, dict):
                raise FileOperationError(f"operation_{idx}_must_be_object")
            unknown = sorted(set(raw) - {"op", "source", "file_id", "destination"})
            if unknown:
                raise FileOperationError(f"unknown_field:{unknown[0]}")
            if "destination" not in raw or raw.get("destination") in {None, ""}:
                raise FileOperationError("missing_destination")
            if not isinstance(raw.get("destination"), str):
                raise FileOperationError("wrong_type:destination")
            if "source" in raw and raw.get("source") is not None and not isinstance(raw.get("source"), str):
                raise FileOperationError("wrong_type:source")
            if "file_id" in raw and raw.get("file_id") is not None and not isinstance(raw.get("file_id"), str):
                raise FileOperationError("wrong_type:file_id")
            if "op" in raw and raw.get("op") is not None and not isinstance(raw.get("op"), str):
                raise FileOperationError("wrong_type:op")
            raw_src_value = raw.get("source") or raw.get("file_id") or ""
            if len(str(raw_src_value)) > 240 or len(raw["destination"]) > 240:
                raise FileOperationError("argument_too_large")
            op = str(raw.get("op") or "rename").strip().lower()
            if op not in {"rename", "move", "copy"}:
                raise FileOperationError(f"unsupported_op:{op}")
            raw_src = str(raw_src_value)
            raw_dst = raw["destination"]
            if raw_src.startswith("f_") and "/" not in raw_src and "\\" not in raw_src:
                raw_src = resolve_file_id(base, raw_src)
            try:
                src = _normalize_rel(raw_src)
                dst = _normalize_rel(raw_dst)
            except FileSecurityError as exc:
                conflicts.append(
                    {
                        "index": idx,
                        "code": "path_escape",
                        "source": raw_src,
                        "destination": raw_dst,
                        "detail": str(exc),
                    }
                )
                normalized_items.append(
                    {"index": idx, "op": op, "source": raw_src, "destination": raw_dst, "ok": False}
                )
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
                normalized_items.append(
                    {"index": idx, "op": op, "source": src, "destination": dst, "ok": False}
                )
                continue

            try:
                src_abs = _resolve_in_jail(base, src)
                dst_abs = _resolve_in_jail(base, dst)
            except FileSecurityError as exc:
                conflicts.append(
                    {
                        "index": idx,
                        "code": "path_escape",
                        "source": src,
                        "destination": dst,
                        "detail": str(exc),
                    }
                )
                normalized_items.append(
                    {"index": idx, "op": op, "source": src, "destination": dst, "ok": False}
                )
                continue
            except PermissionError:
                conflicts.append(
                    {
                        "index": idx,
                        "code": "destination_denied",
                        "source": src,
                        "destination": dst,
                        "detail": "Destination could not be inspected.",
                    }
                )
                normalized_items.append(
                    {"index": idx, "op": op, "source": src, "destination": dst, "ok": False}
                )
                continue
            except OSError:
                conflicts.append(
                    {
                        "index": idx,
                        "code": "destination_unreadable",
                        "source": src,
                        "destination": dst,
                        "detail": "Destination could not be inspected.",
                    }
                )
                normalized_items.append(
                    {"index": idx, "op": op, "source": src, "destination": dst, "ok": False}
                )
                continue

            if src == dst:
                conflicts.append(
                    {
                        "index": idx,
                        "code": "noop",
                        "source": src,
                        "destination": dst,
                        "detail": "Source and destination are identical.",
                    }
                )
            if not src_abs.exists() or not src_abs.is_file():
                conflicts.append(
                    {
                        "index": idx,
                        "code": "missing_source",
                        "source": src,
                        "destination": dst,
                        "detail": "Source file does not exist.",
                    }
                )
            elif op != "copy" and (src in src_set or src in copy_sources):
                conflicts.append(
                    {
                        "index": idx,
                        "code": "duplicate_source" if src in src_set else "source_also_moved",
                        "source": src,
                        "destination": dst,
                        "detail": "Source file listed more than once.",
                    }
                )
            elif op == "copy" and src in src_set:
                conflicts.append(
                    {
                        "index": idx,
                        "code": "source_also_moved",
                        "source": src,
                        "destination": dst,
                        "detail": "A copied source cannot also be moved in the same batch.",
                    }
                )
            if op == "copy":
                copy_sources.add(src)
            else:
                src_set.add(src)
            dest_seen[_key(dst)] = dest_seen.get(_key(dst), 0) + 1
            raw_pairs.append((idx, op, src, dst))
            normalized_items.append(
                {
                    "index": idx,
                    "op": op,
                    "source": src,
                    "destination": dst,
                    "file_id": stable_file_id(base, src),
                    "ok": True,
                }
            )
            # Check destination collision later (after full src_set known, so safe swaps a<->b are allowed)
            _ = dst_abs

        # Second pass: duplicate destinations & existing file collisions (excluding sources being vacated in same batch)
        for idx, op, src, dst in raw_pairs:
            if dest_seen.get(_key(dst), 0) > 1:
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
                try:
                    dst_abs = _resolve_in_jail(base, dst)
                except FileSecurityError:
                    raise
                except (PermissionError, OSError):
                    conflicts.append(
                        {
                            "index": idx,
                            "code": "destination_denied",
                            "source": src,
                            "destination": dst,
                            "detail": "Destination could not be inspected.",
                        }
                    )
                    continue
                if dst_abs.exists() and (op == "copy" or dst not in src_set):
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

        for item in normalized_items:
            if item["ok"]:
                try:
                    source = _resolve_in_jail(base, item["source"])
                    target = _resolve_in_jail(base, item["destination"])
                except FileSecurityError:
                    raise
                except (PermissionError, OSError):
                    item["ok"] = False
                    conflicts.append(
                        {
                            "index": item["index"],
                            "code": "destination_denied",
                            "source": item["source"],
                            "destination": item["destination"],
                            "detail": "Destination could not be inspected.",
                        }
                    )
                    continue
                item["source_sha256"] = _digest(source)
                item["destination_sha256"] = _digest(target) if target.is_file() else None

        payload_hash = _canonical_payload_hash(normalized_items)
        plan_id = f"fplan_{uuid.uuid4().hex[:10]}"
        approval_id = f"fapr_{uuid.uuid4().hex}"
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
            "cancelled": False,
            "deadline": time.monotonic() + self.APPROVAL_TTL,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._plans[plan_id] = deepcopy(plan)

        return {
            "plan_id": plan_id,
            "approval_id": approval_id,
            "payload_hash": payload_hash,
            "operation_count": len(normalized_items),
            "valid_for_seconds": self.APPROVAL_TTL,
            "ready_to_execute": ready,
            "requires_approval": True,
            "conflicts": conflicts,
            "items": normalized_items,
            "created_at": plan["created_at"],
        }

    def recover_interrupted(self, root: Path, *, account_id: str) -> int:
        """Restore a process-interrupted move only from authenticated, intact stage links."""
        base = root.resolve()
        parent = base / ".vayu_stage"
        with self._lock:
            if parent.is_symlink() or getattr(parent, "is_junction", lambda: False)():
                raise FileSecurityError("Invalid staging directory")
            if not parent.exists():
                return 0
            recovered = 0
            for stage in parent.iterdir():
                if stage.is_symlink() or getattr(stage, "is_junction", lambda: False)():
                    raise FileSecurityError("Invalid staging entry")
                journal = stage / "pending.enc"
                if journal.is_symlink():
                    raise FileSecurityError("Invalid journal")
                if not journal.is_file():
                    continue
                try:
                    record = json.loads(self._cipher.decrypt(journal.read_bytes()))
                except (InvalidToken, ValueError) as exc:
                    raise FileOperationError("invalid_journal") from exc
                if (record["root"], record["account"], record["stage"]) != (
                    str(base),
                    account_id,
                    stage.name,
                ):
                    raise FileSecurityError("Journal does not belong to this grant")
                if record.get("kind") == "copy":
                    recovered += self._recover_copy_stage(base, stage, journal, record)
                    continue
                # Preflight every path before removing a single placement.
                rows = []
                for i, (src, dst, digest) in enumerate(record["rows"]):
                    tmp = stage / str(i)
                    if tmp.is_symlink() or not tmp.is_file() or _digest(tmp) != digest:
                        raise FileOperationError("recovery_source_changed")
                    rows.append((_resolve_in_jail(base, src), tmp, _resolve_in_jail(base, dst)))
                placements = {dst: tmp for _, tmp, dst in rows}
                for src, tmp, _ in rows:
                    if (
                        src.exists()
                        and not src.samefile(tmp)
                        and (src not in placements or not src.samefile(placements[src]))
                    ):
                        raise FileOperationError("recovery_destination_conflict")
                for src, tmp, dst in rows:
                    if (
                        dst.exists()
                        and dst.samefile(tmp)
                        and not (src.exists() and src.samefile(tmp))
                    ):
                        dst.unlink()
                for src, tmp, _ in rows:
                    if not src.exists():
                        os.link(tmp, src)
                    if not src.samefile(tmp):
                        raise FileOperationError("recovery_destination_conflict")
                journal.unlink()
                for _, tmp, _ in rows:
                    tmp.unlink()
                stage.rmdir()
                recovered += len(rows)
            return recovered

    def _cancel_requested_for(self, plan_id: str | None) -> bool:
        if not plan_id:
            return False
        with self._lock:
            return plan_id in self._cancel_requested

    def _run_two_phase_moves(
        self,
        base: Path,
        pairs: list[tuple[str, str]],
        account_id: str,
        expected: dict[str, str],
        *,
        plan_id: str | None = None,
    ) -> str | None:
        """Execute moves via temp staging so swaps (a<->b) succeed and errors roll back cleanly."""
        parent = base / ".vayu_stage"
        if parent.is_symlink() or getattr(parent, "is_junction", lambda: False)():
            raise FileSecurityError("Invalid staging directory")
        if parent.exists() and any(parent.glob("*/pending.enc")):
            raise FileOperationError("recovery_required")
        stage_dir = parent / uuid.uuid4().hex
        journal = stage_dir / "pending.enc"
        staged = []
        placed = []
        try:
            stage_dir.mkdir(mode=0o700, parents=True)
            for i, (src, dst) in enumerate(pairs):
                original = _resolve_in_jail(base, src)
                temp = stage_dir / str(i)
                os.link(original, temp, follow_symlinks=False)
                staged.append((original, temp, dst))

            rows = []
            for (src, dst), (_, temp, _) in zip(pairs, staged, strict=True):
                if temp.is_symlink() or _digest(temp) != expected[src]:
                    raise FileOperationError("source_changed_during_staging")
                rows.append((src, dst, expected[src]))
            record = {
                "root": str(base),
                "account": account_id,
                "stage": stage_dir.name,
                "rows": rows,
            }
            with journal.open("xb") as stream:
                stream.write(self._cipher.encrypt(json.dumps(record).encode()))
                stream.flush()
                os.fsync(stream.fileno())

            # Prove staging is supported for the whole batch before removing names.
            for original, temp, _ in staged:
                if not temp.samefile(original) or temp.is_symlink():
                    raise FileSecurityError("Source changed during staging")
                original.unlink()

            # Keep the staged originals until every no-clobber link succeeds.
            cancelled_at = None
            for index, (_, temp, dst) in enumerate(staged):
                if index > 0 and self._cancel_requested_for(plan_id):
                    cancelled_at = index
                    break
                target = _resolve_in_jail(base, dst)
                target.parent.mkdir(parents=True, exist_ok=True)
                os.link(temp, target)
                placed.append((temp, target))
                if index == 0 and plan_id and os.environ.get("VAYU_PAUSE_AFTER_BULK_ITEM") == "1":
                    marker = parent / "pause.marker"
                    marker.write_text("paused", encoding="utf-8")
                    deadline = time.monotonic() + 20
                    while time.monotonic() < deadline and not self._cancel_requested_for(plan_id):
                        time.sleep(0.05)
                    marker.unlink(missing_ok=True)
            if cancelled_at is not None:
                for original, temp, _dst in staged[cancelled_at:]:
                    if not original.exists():
                        os.link(temp, original)
                    elif not original.samefile(temp):
                        raise FileOperationError("recovery_destination_conflict")
                for _, dst, digest in rows[:cancelled_at]:
                    if _digest(_resolve_in_jail(base, dst)) != digest:
                        raise FileOperationError("destination_digest_mismatch")
                journal.unlink()
                for _, temp, _ in staged:
                    temp.unlink(missing_ok=True)
                try:
                    stage_dir.rmdir()
                    parent.rmdir()
                except OSError:
                    pass
                self._cancelled_pairs = pairs[:cancelled_at]
                self._pending_pairs = pairs[cancelled_at:]
                return None
            for _, dst, digest in rows:
                if _digest(_resolve_in_jail(base, dst)) != digest:
                    raise FileOperationError("destination_digest_mismatch")
            journal.unlink()
        except (OSError, FileSecurityError, FileOperationError) as exc:
            unresolved = []
            for temp, target in reversed(placed):
                try:
                    if not temp.samefile(target):
                        raise FileExistsError
                    target.unlink()
                except OSError:
                    unresolved.append(target.relative_to(base).as_posix())
            for original, temp, _ in staged:
                try:
                    if not original.exists():
                        os.link(temp, original)
                    elif not original.samefile(temp):
                        raise FileExistsError
                except OSError:
                    unresolved.append(original.relative_to(base).as_posix())
            if not unresolved:
                journal.unlink(missing_ok=True)
                for _, temp, _ in staged:
                    temp.unlink()
            result = "recovery_required" if unresolved else "rolled_back"
            raise FileOperationError(
                f"{result}:batch={stage_dir.name}:staged={len(staged)}:"
                f"placed={len(placed)}:unresolved={unresolved}"
            ) from exc
        else:
            cleanup_pending = None
            for _, temp, _ in staged:
                try:
                    temp.unlink()
                except OSError:
                    cleanup_pending = stage_dir.name
            return cleanup_pending
        finally:
            try:
                stage_dir.rmdir()
                parent.rmdir()
            except OSError:
                pass

    def cancel_bulk(self, *, account_id: str, plan_id: str) -> dict[str, Any]:
        with self._lock:
            plan = self._plans.get(plan_id)
            if not plan or plan["account_id"] != account_id:
                raise KeyError("plan_not_found")
            if plan["consumed"] and plan_id in self._running:
                self._cancel_requested.add(plan_id)
                return {
                    "plan_id": plan_id,
                    "cancelled": True,
                    "in_progress": True,
                    "approval_id": plan["approval_id"],
                    "payload_hash": plan["payload_hash"],
                }
            if plan["consumed"]:
                raise FileOperationError("approval_already_consumed")
            plan["cancelled"] = True
            return {
                "plan_id": plan_id,
                "cancelled": True,
                "approval_id": plan["approval_id"],
                "payload_hash": plan["payload_hash"],
            }

    def revise_bulk(
        self,
        root: Path,
        *,
        account_id: str,
        plan_id: str,
        destination: str,
    ) -> dict[str, Any]:
        with self._lock:
            plan = self._plans.get(plan_id)
            if not plan or plan["account_id"] != account_id:
                raise KeyError("plan_not_found")
            if plan["consumed"] or plan.get("cancelled"):
                raise FileOperationError("approval_no_longer_valid")
            previous_hash = plan["payload_hash"]
            previous_approval = plan["approval_id"]
            operations = [
                {
                    "op": item["op"],
                    "source": item["source"],
                    "destination": destination if index == 0 else item["destination"],
                }
                for index, item in enumerate(plan["items"])
            ]
            plan["cancelled"] = True
        revised = self.preview_bulk(root, account_id=account_id, operations=operations)
        revised["previous_approval_id"] = previous_approval
        revised["previous_payload_hash"] = previous_hash
        revised["approval_replaced"] = previous_hash != revised["payload_hash"]
        return revised

    def _recover_copy_stage(
        self, base: Path, stage: Path, journal: Path, record: dict[str, Any]
    ) -> int:
        rows = []
        for i, (src, dst, digest) in enumerate(record["rows"]):
            tmp = stage / str(i)
            if tmp.is_symlink() or not tmp.is_file() or _digest(tmp) != digest:
                raise FileOperationError("recovery_source_changed")
            source = _resolve_in_jail(base, src)
            target = _resolve_in_jail(base, dst)
            if not source.is_file() or _digest(source) != digest:
                raise FileOperationError("recovery_source_changed")
            if target.exists() and (not target.is_file() or _digest(target) != digest):
                raise FileOperationError("recovery_destination_conflict")
            rows.append((source, tmp, target))
        journal.unlink()
        for _source, tmp, _target in rows:
            tmp.unlink()
        stage.rmdir()
        return len(rows)

    def _place_copies(
        self,
        base: Path,
        pairs: list[tuple[str, str]],
        expected: dict[str, str],
        account_id: str,
    ) -> list[tuple[str, str]]:
        if not pairs:
            return []
        parent = base / ".vayu_stage"
        if parent.is_symlink() or getattr(parent, "is_junction", lambda: False)():
            raise FileSecurityError("Invalid staging directory")
        if parent.exists() and any(parent.glob("*/pending.enc")):
            raise FileOperationError("recovery_required")
        stage_dir = parent / uuid.uuid4().hex
        journal = stage_dir / "pending.enc"
        staged: list[tuple[Path, Path, str]] = []
        placed: list[tuple[str, str]] = []
        try:
            stage_dir.mkdir(mode=0o700, parents=True)
            for i, (src, dst) in enumerate(pairs):
                source = _resolve_in_jail(base, src)
                if _digest(source) != expected[src]:
                    raise FileOperationError("source_changed_preview_again")
                temp = stage_dir / str(i)
                os.link(source, temp, follow_symlinks=False)
                staged.append((source, temp, dst))
            record = {
                "root": str(base),
                "account": account_id,
                "stage": stage_dir.name,
                "kind": "copy",
                "rows": [(src, dst, expected[src]) for src, dst in pairs],
            }
            with journal.open("xb") as stream:
                stream.write(self._cipher.encrypt(json.dumps(record).encode()))
                stream.flush()
                os.fsync(stream.fileno())
            if os.environ.get("VAYU_CRASH_AFTER_COPY_STAGE") == "1":
                os._exit(41)
            for (src, dst), (source, temp, _) in zip(pairs, staged, strict=True):
                target = _resolve_in_jail(base, dst)
                if target.exists():
                    raise FileOperationError(f"destination_collision_at_execute:{dst}")
                target.parent.mkdir(parents=True, exist_ok=True)
                with temp.open("rb") as incoming, target.open("xb") as outgoing:
                    while True:
                        chunk = incoming.read(1024 * 1024)
                        if not chunk:
                            break
                        outgoing.write(chunk)
                    outgoing.flush()
                    os.fsync(outgoing.fileno())
                if _digest(target) != expected[src] or _digest(source) != expected[src]:
                    raise FileOperationError("destination_digest_mismatch")
                placed.append((src, dst))
            journal.unlink()
            for _source, temp, _dst in staged:
                temp.unlink()
            stage_dir.rmdir()
            try:
                parent.rmdir()
            except OSError:
                pass
        except (OSError, FileSecurityError, FileOperationError) as exc:
            unresolved = []
            for _src, dst in reversed(placed):
                try:
                    _resolve_in_jail(base, dst).unlink()
                except OSError:
                    unresolved.append(dst)
            if not unresolved:
                journal.unlink(missing_ok=True)
                for _source, temp, _dst in staged:
                    temp.unlink(missing_ok=True)
                try:
                    stage_dir.rmdir()
                    parent.rmdir()
                except OSError:
                    pass
            if isinstance(exc, FileOperationError) and not placed and not unresolved and not journal.exists():
                raise
            result = "recovery_required" if unresolved or journal.exists() else "rolled_back"
            raise FileOperationError(
                f"{result}:batch={stage_dir.name}:staged={len(pairs)}:placed={len(placed)}:unresolved={unresolved}"
            ) from exc
        return placed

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
            if not plan or plan["account_id"] != account_id:
                raise KeyError("plan_not_found")
            if time.monotonic() >= plan["deadline"]:
                raise FileOperationError("approval_expired_preview_again")
            if plan.get("cancelled"):
                raise FileOperationError("approval_cancelled")
            if plan["consumed"]:
                raise FileOperationError("approval_already_consumed")
            if plan["approval_id"] != approval_id:
                raise PermissionError("invalid_approval_id")
            if plan["payload_hash"] != expected_payload_hash:
                raise FileOperationError("payload_hash_mismatch")
            if not plan["ready_to_execute"]:
                raise FileOperationError("plan_has_conflicts")
            plan["consumed"] = True
            self._running.add(plan_id)
            items = list(plan["items"])
            planned_root = plan["root"]

        try:
            return self._execute_consumed(
                root,
                account_id=account_id,
                plan_id=plan_id,
                items=items,
                planned_root=planned_root,
            )
        finally:
            with self._lock:
                self._running.discard(plan_id)
                self._cancel_requested.discard(plan_id)

    def _execute_consumed(
        self,
        root: Path,
        *,
        account_id: str,
        plan_id: str,
        items: list[dict[str, Any]],
        planned_root: str,
    ) -> dict[str, Any]:
        with self._mutation_lock:
            base = root.resolve()
            if str(base) != planned_root:
                raise FileSecurityError("authorized_root_mismatch")
            self._cancelled_pairs = []
            self._pending_pairs = []

            # Fresh pre-mutation re-check
            pairs: list[tuple[str, str]] = []
            copies: list[tuple[str, str]] = []
            src_set = {it["source"] for it in items if it["op"] != "copy"}
            for it in items:
                try:
                    src_abs = _resolve_in_jail(base, it["source"])
                    dst_abs = _resolve_in_jail(base, it["destination"])
                except FileSecurityError:
                    raise
                except (PermissionError, OSError) as exc:
                    raise FileOperationError("destination_denied") from exc
                if not src_abs.exists() or not src_abs.is_file():
                    raise FileOperationError(f"source_missing_at_execute:{it['source']}")
                if dst_abs.exists() and (it["op"] == "copy" or it["destination"] not in src_set):
                    raise FileOperationError(
                        f"destination_collision_at_execute:{it['destination']}"
                    )
                if _digest(src_abs) != it["source_sha256"]:
                    raise FileOperationError("source_changed_preview_again")
                if it["op"] == "copy":
                    copies.append((it["source"], it["destination"]))
                else:
                    pairs.append((it["source"], it["destination"]))

            placed_copies = self._place_copies(
                base,
                copies,
                {it["source"]: it["source_sha256"] for it in items if it["op"] == "copy"},
                account_id,
            )
            try:
                cleanup = None
                if pairs:
                    cleanup = self._run_two_phase_moves(
                        base,
                        pairs,
                        account_id,
                        {it["source"]: it["source_sha256"] for it in items if it["op"] != "copy"},
                        plan_id=plan_id,
                    )
            except FileOperationError:
                for _src, dst in placed_copies:
                    try:
                        _resolve_in_jail(base, dst).unlink()
                    except OSError:
                        pass
                raise
            cancelled = bool(self._pending_pairs)
            placed_pairs = list(self._cancelled_pairs) if cancelled else pairs
            pending_pairs = list(self._pending_pairs)
            remember_file_moves(base, placed_pairs)

            batch_id = f"fbatch_{uuid.uuid4().hex[:10]}"
            batch = {
                "batch_id": batch_id,
                "plan_id": plan_id,
                "account_id": account_id,
                "root": str(base),
                "pairs": placed_pairs,
                "copies": copies,
                "digests": {dst: digest for dst, digest in (
                    (dst, next(it["source_sha256"] for it in items if it["destination"] == dst))
                    for _src, dst in placed_pairs
                )} | {
                    it["destination"]: it["source_sha256"] for it in items if it["op"] == "copy"
                },
                "rolled_back": False,
                "cancelled": cancelled,
                "unmoved_pairs": pending_pairs,
                "executed_at": datetime.now(UTC).isoformat(),
            }
            with self._lock:
                self._batches[batch_id] = batch
            self._save_batch(base, batch)

            return {
                "batch_id": batch_id,
                "plan_id": plan_id,
                "status": "cancelled" if cancelled else "completed",
                "moved_count": len(placed_pairs),
                "copied_count": len(copies),
                "pending_count": len(pending_pairs),
                "cleanup_pending": cleanup,
                "operations": [{"source": s, "destination": d} for s, d in placed_pairs + copies],
                "pending": [{"source": s, "destination": d} for s, d in pending_pairs],
                "reversible": True,
                "executed_at": batch["executed_at"],
            }

    def _checked_batch_id(self, batch_id: str) -> str:
        if not batch_id or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_" for ch in batch_id):
            raise KeyError("batch_not_found")
        return batch_id

    def _batch_path(self, root: Path, batch_id: str) -> Path:
        folder = root / ".vayu_batches"
        folder.mkdir(mode=0o700, exist_ok=True)
        return folder / f"{self._checked_batch_id(batch_id)}.enc"

    def _save_batch(self, root: Path, batch: dict[str, Any]) -> None:
        path = self._batch_path(root, batch["batch_id"])
        path.write_bytes(self._cipher.encrypt(json.dumps(batch).encode("utf-8")))

    def _load_batch(self, root: Path, batch_id: str) -> dict[str, Any] | None:
        batch_id = self._checked_batch_id(batch_id)
        with self._lock:
            cached = self._batches.get(batch_id)
        if cached is not None:
            return cached
        path = root / ".vayu_batches" / f"{batch_id}.enc"
        if not path.is_file():
            return None
        try:
            batch = json.loads(self._cipher.decrypt(path.read_bytes()).decode("utf-8"))
        except (InvalidToken, UnicodeDecodeError, json.JSONDecodeError, OSError):
            return None
        if not isinstance(batch, dict) or batch.get("batch_id") != batch_id:
            return None
        with self._lock:
            self._batches[batch_id] = batch
        return batch

    def preview_rollback(
        self,
        root: Path,
        *,
        account_id: str,
        batch_id: str,
    ) -> dict[str, Any]:
        base = root.resolve()
        batch = self._load_batch(base, batch_id)
        if not batch or batch["account_id"] != account_id:
            raise KeyError("batch_not_found")
        if str(base) != batch["root"]:
            raise FileSecurityError("authorized_root_mismatch")
        if batch["rolled_back"]:
            raise FileOperationError("batch_already_rolled_back")
        compatible, conflicts = self._classify_rollback(base, batch)
        return {
            "batch_id": batch_id,
            "dispatched": False,
            "mutated": False,
            "compatible": [{"source": src, "destination": dst} for src, dst in compatible],
            "conflicts": conflicts,
            "explanation": "Preview only. Compatible files can return. Conflicting edits stay.",
        }

    def _classify_rollback(
        self, base: Path, batch: dict[str, Any]
    ) -> tuple[list[tuple[str, str]], list[dict[str, Any]]]:
        pending = list(batch.get("pending_pairs") or batch["pairs"])
        pending_copies = list(batch.get("pending_copies") or batch.get("copies") or [])
        reverse_pairs = [(dst, src) for src, dst in reversed(pending)]
        intact: list[tuple[str, str]] = []
        compatible_copies: list[tuple[str, str]] = []
        conflicts: list[dict[str, Any]] = []
        digests = batch.get("digests") or {}
        for src, dst in pending_copies:
            copied = _resolve_in_jail(base, dst)
            if not copied.exists() or not copied.is_file():
                conflicts.append({"path": dst, "reason": "rollback_source_missing"})
                continue
            expected = digests.get(dst)
            if expected is None or _digest(copied) != expected:
                conflicts.append({"path": dst, "reason": "rollback_source_changed"})
                continue
            compatible_copies.append((dst, src))
        for cur_src, orig_dst in reverse_pairs:
            cur_abs = _resolve_in_jail(base, cur_src)
            if not cur_abs.exists() or not cur_abs.is_file():
                conflicts.append({"path": cur_src, "reason": "rollback_source_missing"})
                continue
            expected = digests.get(cur_src)
            if expected is None or _digest(cur_abs) != expected:
                conflicts.append({"path": cur_src, "reason": "rollback_source_changed"})
                continue
            intact.append((cur_src, orig_dst))
        # A destination may stay occupied only when that occupant is itself returning.
        sources = {src for src, _dst in intact}
        compatible: list[tuple[str, str]] = []
        for cur_src, orig_dst in intact:
            orig_abs = _resolve_in_jail(base, orig_dst)
            if orig_abs.exists() and orig_dst not in sources:
                conflicts.append({"path": orig_dst, "reason": "rollback_destination_collision"})
                continue
            compatible.append((cur_src, orig_dst))
        compatible.extend(compatible_copies)
        return compatible, conflicts

    def _closed_rollback_slice(
        self, base: Path, compatible: list[tuple[str, str]], max_operations: int | None
    ) -> list[tuple[str, str]]:
        if max_operations is None:
            return compatible
        chosen: list[tuple[str, str]] = []
        for pair in compatible:
            if len(chosen) >= max_operations:
                break
            trial = [*chosen, pair]
            sources = {src for src, _dst in trial}
            if all(
                not _resolve_in_jail(base, dst).exists() or dst in sources for _src, dst in trial
            ):
                chosen = trial
            else:
                break
        return chosen

    def rollback_bulk(
        self,
        root: Path,
        *,
        account_id: str,
        batch_id: str,
        max_operations: int | None = None,
    ) -> dict[str, Any]:
        base = root.resolve()
        batch = self._load_batch(base, batch_id)
        if not batch or batch["account_id"] != account_id:
            raise KeyError("batch_not_found")
        if batch["rolled_back"]:
            raise FileOperationError("batch_already_rolled_back")
        if str(base) != batch["root"]:
            raise FileSecurityError("authorized_root_mismatch")

        compatible, conflicts = self._classify_rollback(base, batch)
        copy_pairs = {(dst, src) for src, dst in (batch.get("pending_copies") or batch.get("copies") or [])}
        move_compatible = [pair for pair in compatible if pair not in copy_pairs]
        copy_compatible = [pair for pair in compatible if pair in copy_pairs]
        move_compatible = self._closed_rollback_slice(base, move_compatible, max_operations)
        if max_operations is not None:
            copy_compatible = copy_compatible[: max(0, max_operations - len(move_compatible))]
        compatible = move_compatible + copy_compatible
        if not compatible and conflicts:
            raise FileOperationError(conflicts[0]["reason"])
        cleanup = None
        if move_compatible:
            cleanup = self._run_two_phase_moves(base, move_compatible, account_id, batch["digests"])
            remember_file_moves(base, move_compatible)
        for copied, _source in copy_compatible:
            _resolve_in_jail(base, copied).unlink()
        restored = {(src, dst) for src, dst in move_compatible}
        pending = []
        for src, dst in batch.get("pending_pairs") or batch["pairs"]:
            if (dst, src) not in restored:
                pending.append((src, dst))
        restored_copies = {(src, dst) for src, dst in copy_compatible}
        pending_copies = []
        for src, dst in batch.get("pending_copies") or batch.get("copies") or []:
            if (dst, src) not in restored_copies:
                pending_copies.append((src, dst))
        batch["pending_pairs"] = pending
        batch["pending_copies"] = pending_copies
        batch["rolled_back"] = not pending and not pending_copies
        with self._lock:
            self._batches[batch_id] = batch
        self._save_batch(base, batch)
        status = "rolled_back" if batch["rolled_back"] else "partial"
        return {
            "batch_id": batch_id,
            "status": status,
            "restored_count": len(compatible),
            "pending_count": len(pending) + len(pending_copies),
            "conflicts": conflicts,
            "cleanup_pending": cleanup,
            "operations": [{"source": s, "destination": d} for s, d in compatible],
            "rolled_back_at": datetime.now(UTC).isoformat(),
        }
