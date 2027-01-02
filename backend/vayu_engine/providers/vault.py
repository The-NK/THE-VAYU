"""Encrypted, write-only, N-scale owner credential vault with dynamic env discovery.

Security invariants:
- Strictly owner-only at the service layer (`actor_role == "owner"`).
- Raw credentials are never returned in list, detail, audit, backup, or test responses.
- Deduplication uses a vault-local random HMAC-SHA256 salt stored only inside the
  encrypted vault file; `dedup_tag` is never serialized into public metadata.
- Dynamic env discovery supports base names and arbitrarily numbered suffixes
  (`_1`, `_2`, ..., `_9999`) with zero hardcoded key-count ceiling.
- Optimistic concurrency (`version` / `expected_version`) prevents lost updates.
"""

from __future__ import annotations

import copy
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
import uuid
from collections import deque
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

KNOWN_PROVIDERS = frozenset(
    {
        "openai",
        "openai_compatible",
        "gemini",
        "anthropic",
        "openrouter",
        "nvidia",
        "tavily",
        "brave",
        "custom",
    }
)
VALID_STATUSES = frozenset({"enabled", "disabled", "revoked"})
BACKUP_RECORD_LIMIT = 500
ENV_KEY_PREFIXES: dict[str, str] = {
    "OPENAI_API_KEY": "openai",
    "GEMINI_API_KEY": "gemini",
    "GOOGLE_API_KEY": "gemini",
    "ANTHROPIC_API_KEY": "anthropic",
    "NVIDIA_API_KEY": "nvidia",
    "OPENROUTER_API_KEY": "openrouter",
    "TAVILY_API_KEY": "tavily",
    "BRAVE_API_KEY": "brave",
    "VAYU_LLM_API_KEY": "openai_compatible",
    "VAYU_PROVIDER_KEY": "custom",
}
_NUMBERED_ENV_RE = re.compile(
    r"^(" + "|".join(map(re.escape, ENV_KEY_PREFIXES)) + r")(?:_([0-9]+))?$"
)


def _env_order(name: str):
    match = _NUMBERED_ENV_RE.fullmatch(name)
    if not match:
        return (name, 0, "", "")
    digits = (match[2] or "").lstrip("0") or ("0" if match[2] else "")
    return (match[1], len(digits), digits, name)


class VaultError(ValueError):
    """Raised on validation or duplicate errors in the credential vault."""


class VaultConflictError(RuntimeError):
    """Raised when optimistic concurrency version check fails or duplicate exists."""


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _validate_secret_format(raw_secret: str) -> str:
    val = raw_secret
    if not val or len(val) < 12 or len(val) > 512:
        raise VaultError("Credential must be between 12 and 512 characters.")
    if any(not (33 <= ord(ch) <= 126) for ch in val):
        raise VaultError("Credential must contain printable ASCII characters without whitespace.")
    return val


def _masked_hint(raw_secret: str) -> str:
    if len(raw_secret) >= 16:
        return f"****{raw_secret[-4:]}"
    return "****"


def _normalize_provider(provider: str) -> str:
    clean = provider.strip().lower()
    if clean not in KNOWN_PROVIDERS:
        raise VaultError(f"Unsupported provider '{provider}'.")
    return clean


def redact_secrets(text: str, secrets_to_scrub: list[str]) -> str:
    out = text
    for sec in secrets_to_scrub:
        if sec and len(sec) >= 6:
            out = out.replace(sec, "[REDACTED]")
    return out


class OwnerCredentialVault:
    """Owner-only encrypted credential registry supporting N dynamic keys."""

    def __init__(self, path: Path, fernet: Fernet) -> None:
        self.path = path
        self._fernet = fernet
        self._salt: str = secrets.token_hex(32)
        self._records: dict[str, dict[str, Any]] = {}
        self._retired: set[str] = set()
        self._audit: deque[dict[str, Any]] = deque(maxlen=500)
        self._inflight: dict[str, int] = {}
        self._uncertain: set[str] = set()
        self._lock = threading.RLock()
        self.load()

    def _require_owner(self, actor_role: str) -> None:
        if actor_role != "owner":
            raise PermissionError("owner_required")

    def _dedup_tag(self, provider: str, raw_secret: str) -> str:
        msg = f"{provider}:{raw_secret}".encode()
        return hmac.new(self._salt.encode("utf-8"), msg, hashlib.sha256).hexdigest()

    def _log_admin(
        self,
        *,
        actor_principal: str,
        action: str,
        credential_id: str | None = None,
        provider: str | None = None,
        detail: str = "",
    ) -> None:
        scrub = [r["secret"] for r in self._records.values() if r.get("secret")]
        self._audit.append(
            {
                "audit_id": f"adm_{uuid.uuid4().hex[:10]}",
                "timestamp": _now_iso(),
                "actor_principal": actor_principal,
                "action": action,
                "credential_id": credential_id,
                "provider": provider,
                "detail": redact_secrets(detail, scrub)[:240],
            }
        )

    def load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = self._fernet.decrypt(self.path.read_bytes())
            payload = json.loads(raw.decode("utf-8"))
            if isinstance(payload, dict) and payload.get("schema_version") == 1:
                self._salt = str(payload.get("salt") or self._salt)
                self._retired = set(payload.get("retired", []))
                recs = payload.get("records") or {}
                if isinstance(recs, dict):
                    self._records = recs
                aud = payload.get("audit") or []
                if isinstance(aud, list):
                    self._audit = deque(aud[-500:], maxlen=500)
        except (InvalidToken, ValueError, OSError):
            # Preserve existing file on corruption; do not overwrite silently.
            return

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": 1,
            "salt": self._salt,
            "retired": sorted(self._retired),
            "records": self._records,
            "audit": list(self._audit),
            "updated_at": _now_iso(),
        }
        encrypted = self._fernet.encrypt(json.dumps(payload, sort_keys=True).encode("utf-8"))
        tmp = self.path.with_suffix(".tmp")
        tmp.write_bytes(encrypted)
        os.replace(tmp, self.path)

    def _snapshot(self) -> tuple[Any, ...]:
        return (
            copy.deepcopy(self._records),
            set(self._retired),
            deque(self._audit, maxlen=500),
            set(self._uncertain),
        )

    def _persist(self, snapshot: tuple[Any, ...]) -> None:
        try:
            self.save()
        except OSError as exc:
            self._records, retired, audit, uncertain = snapshot
            self._retired = retired
            self._audit = audit
            self._uncertain = uncertain
            raise VaultError("storage_unavailable") from exc

    def begin_authorized_use(self, credential_id: str, *, actor_role: str) -> None:
        self._require_owner(actor_role)
        rec = self._records.get(credential_id)
        if not rec:
            raise KeyError("credential_not_found")
        if credential_id in self._uncertain:
            raise VaultError("uncertain_external_effect")
        if rec["status"] != "enabled" or not rec.get("secret"):
            raise VaultError("credential_unavailable")
        self._inflight[credential_id] = self._inflight.get(credential_id, 0) + 1

    def finish_authorized_use(self, credential_id: str, *, actor_role: str) -> None:
        self._require_owner(actor_role)
        current = self._inflight.get(credential_id, 0)
        self._inflight[credential_id] = max(0, current - 1)

    def _public_view(self, rec: dict[str, Any]) -> dict[str, Any]:
        # Intentionally excludes `secret` and `dedup_tag`.
        return {
            "credential_id": rec["credential_id"],
            "provider": rec["provider"],
            "label": rec["label"],
            "project_group": rec["project_group"],
            "quota_identity": rec["quota_identity"],
            "status": rec["status"],
            "source": rec["source"],
            "masked_hint": rec["masked_hint"],
            "version": rec["version"],
            "has_secret": bool(rec.get("secret")),
            "reentry_required": bool(rec.get("reentry_required", False)),
            "overlap_until": rec.get("overlap_until"),
            "rotation_pending": bool(rec.get("pending_secret")),
            "models": list(rec.get("models") or []),
            "endpoint": rec.get("endpoint"),
            "created_at": rec["created_at"],
            "updated_at": rec["updated_at"],
        }

    def discover_env_credentials(
        self, env: Mapping[str, str] | None = None, *, actor_role: str = "owner"
    ) -> dict[str, Any]:
        """Dynamically scan env vars for base and arbitrarily numbered provider keys."""
        self._require_owner(actor_role)
        source_env = env if env is not None else os.environ
        snapshot = self._snapshot()
        discovered = 0
        skipped_malformed = 0
        skipped_empty = 0
        duplicates = 0
        for name in sorted(source_env, key=_env_order):
            match = _NUMBERED_ENV_RE.fullmatch(name)
            if not match:
                continue
            raw_val = (source_env.get(name) or "").strip()
            if not raw_val:
                skipped_empty += 1
                continue
            base_name, suffix = match.group(1), match.group(2)
            provider = ENV_KEY_PREFIXES[base_name]
            try:
                _validate_secret_format(raw_val)
            except VaultError:
                skipped_malformed += 1
                continue
            tag = self._dedup_tag(provider, raw_val)
            if tag in self._retired or any(r.get("dedup_tag") == tag and r["status"] != "revoked" for r in self._records.values()):
                duplicates += 1
                continue
            label = f"{provider} env" + (f" #{suffix}" if suffix else " base")
            cid = f"crd_env_{uuid.uuid4().hex[:10]}"
            now = _now_iso()
            self._records[cid] = {
                "credential_id": cid,
                "provider": provider,
                "label": label,
                "project_group": f"{provider}_env_{suffix or '0'}",
                "quota_identity": "unknown",
                "status": "enabled",
                "source": f"env:{name}",
                "masked_hint": _masked_hint(raw_val),
                "dedup_tag": tag,
                "secret": raw_val,
                "version": 1,
                "reentry_required": False,
                "overlap_until": None,
                "models": [],
                "created_at": now,
                "updated_at": now,
            }
            discovered += 1
            self._log_admin(
                actor_principal="system:env_discovery",
                action="credential.discovered",
                credential_id=cid,
                provider=provider,
                detail=f"Discovered from {name}",
            )
        if discovered:
            self._persist(snapshot)
        return {
            "discovered": discovered,
            "skipped_malformed": skipped_malformed,
            "skipped_empty": skipped_empty,
            "duplicates": duplicates,
            "total_records": len(self._records),
        }

    def add_credential(
        self,
        *,
        actor_role: str,
        actor_principal: str = "prn_owner",
        provider: str,
        label: str,
        secret_value: str,
        project_group: str = "default",
        quota_identity: str = "unknown",
        models: list[str] | None = None,
        endpoint: str | None = None,
    ) -> dict[str, Any]:
        self._require_owner(actor_role)
        prov = _normalize_provider(provider)
        clean_label = label.strip()[:80]
        if not clean_label:
            raise VaultError("Label is required.")
        clean_secret = _validate_secret_format(secret_value)
        clean_endpoint = (endpoint or "").strip() or None
        if clean_endpoint:
            from vayu_engine.research.search import ResearchSecurityError, validate_research_url

            try:
                validate_research_url(clean_endpoint, resolve_dns=True)
            except ResearchSecurityError as exc:
                raise VaultError("private_endpoint_blocked") from exc
        snapshot = self._snapshot()
        tag = self._dedup_tag(prov, clean_secret)
        for existing in self._records.values():
            if existing.get("dedup_tag") == tag and existing["status"] != "revoked":
                raise VaultConflictError("duplicate_credential")
        cid = f"crd_{uuid.uuid4().hex[:12]}"
        now = _now_iso()
        rec = {
            "credential_id": cid,
            "provider": prov,
            "label": clean_label,
            "project_group": (project_group or "default").strip()[:64],
            "quota_identity": (quota_identity or "unknown").strip()[:64],
            "status": "enabled",
            "source": "owner_vault",
            "masked_hint": _masked_hint(clean_secret),
            "dedup_tag": tag,
            "secret": clean_secret,
            "version": 1,
            "reentry_required": False,
            "overlap_until": None,
            "models": list(models or [])[:20],
            "endpoint": clean_endpoint,
            "created_at": now,
            "updated_at": now,
        }
        self._records[cid] = rec
        self._log_admin(
            actor_principal=actor_principal,
            action="credential.added",
            credential_id=cid,
            provider=prov,
            detail=f"Added credential '{clean_label}'",
        )
        self._persist(snapshot)
        return self._public_view(rec)

    def rotate_credential(
        self,
        credential_id: str,
        *,
        actor_role: str,
        actor_principal: str = "prn_owner",
        new_secret_value: str,
        expected_version: int,
        overlap_seconds: int = 0,
        label: str | None = None,
    ) -> dict[str, Any]:
        self._require_owner(actor_role)
        with self._lock:
            return self._rotate_locked(
                credential_id,
                actor_principal=actor_principal,
                new_secret_value=new_secret_value,
                expected_version=expected_version,
                overlap_seconds=overlap_seconds,
                label=label,
            )

    def _rotate_locked(
        self,
        credential_id: str,
        *,
        actor_principal: str,
        new_secret_value: str,
        expected_version: int,
        overlap_seconds: int,
        label: str | None,
    ) -> dict[str, Any]:
        rec = self._records.get(credential_id)
        if not rec:
            raise KeyError("credential_not_found")
        if rec["version"] != expected_version:
            raise VaultConflictError("version_conflict")
        snapshot = self._snapshot()
        clean_secret = _validate_secret_format(new_secret_value)
        new_tag = self._dedup_tag(rec["provider"], clean_secret)
        for other_id, other in self._records.items():
            if other_id != credential_id and other.get("dedup_tag") == new_tag and other["status"] != "revoked":
                raise VaultConflictError("duplicate_credential")
        now = _now_iso()
        rec["pending_secret"] = clean_secret
        rec["pending_dedup_tag"] = new_tag
        rec["pending_masked_hint"] = _masked_hint(clean_secret)
        rec["reentry_required"] = False
        rec["version"] = rec["version"] + 1
        rec["updated_at"] = now
        if label is not None and label.strip():
            rec["label"] = label.strip()[:80]
        if overlap_seconds > 0:
            rec["overlap_until"] = (
                datetime.now(UTC) + timedelta(seconds=min(overlap_seconds, 86400))
            ).isoformat()
        else:
            rec["overlap_until"] = None
        self._log_admin(
            actor_principal=actor_principal,
            action="credential.rotation_staged",
            credential_id=credential_id,
            provider=rec["provider"],
            detail=f"Staged rotation v{rec['version']} until validation (overlap={overlap_seconds}s)",
        )
        self._persist(snapshot)
        return self._public_view(rec)

    def cancel_pending_rotation(
        self,
        credential_id: str,
        *,
        actor_role: str,
        actor_principal: str = "prn_owner",
        expected_version: int,
    ) -> dict[str, Any]:
        self._require_owner(actor_role)
        with self._lock:
            rec = self._records.get(credential_id)
            if not rec:
                raise KeyError("credential_not_found")
            if rec["version"] != expected_version:
                raise VaultConflictError("version_conflict")
            if not rec.get("pending_secret"):
                raise VaultConflictError("rotation_not_pending")
            snapshot = self._snapshot()
            self._clear_pending(rec)
            rec["overlap_until"] = None
            rec["version"] = rec["version"] + 1
            rec["updated_at"] = _now_iso()
            self._log_admin(
                actor_principal=actor_principal,
                action="credential.rotation_cancelled",
                credential_id=credential_id,
                provider=rec["provider"],
                detail=f"Cancelled pending rotation; kept credential v{rec['version']}",
            )
            self._persist(snapshot)
            view = self._public_view(rec)
            view["cancelled"] = True
            return view

    def _clear_pending(self, rec: dict[str, Any]) -> None:
        rec.pop("pending_secret", None)
        rec.pop("pending_dedup_tag", None)
        rec.pop("pending_masked_hint", None)

    def _promote_pending(self, rec: dict[str, Any]) -> None:
        pending = rec.get("pending_secret")
        if not pending:
            return
        if rec.get("dedup_tag") and rec["dedup_tag"] != rec.get("pending_dedup_tag"):
            self._retired.add(rec["dedup_tag"])
        rec["secret"] = pending
        rec["dedup_tag"] = rec.get("pending_dedup_tag") or self._dedup_tag(rec["provider"], pending)
        rec["masked_hint"] = rec.get("pending_masked_hint") or _masked_hint(pending)
        if rec["status"] == "revoked":
            rec["status"] = "enabled"
        self._clear_pending(rec)

    def set_status(
        self,
        credential_id: str,
        *,
        actor_role: str,
        actor_principal: str = "prn_owner",
        status: str,
        expected_version: int | None = None,
    ) -> dict[str, Any]:
        self._require_owner(actor_role)
        with self._lock:
            return self._set_status_locked(
                credential_id,
                actor_principal=actor_principal,
                status=status,
                expected_version=expected_version,
            )

    def _set_status_locked(
        self,
        credential_id: str,
        *,
        actor_principal: str,
        status: str,
        expected_version: int | None,
    ) -> dict[str, Any]:
        if status not in VALID_STATUSES:
            raise VaultError("invalid_status")
        rec = self._records.get(credential_id)
        if not rec:
            raise KeyError("credential_not_found")
        if expected_version is not None and rec["version"] != expected_version:
            raise VaultConflictError("version_conflict")
        snapshot = self._snapshot()
        rec["status"] = status
        if status == "revoked":
            if rec.get("dedup_tag"):
                self._retired.add(rec["dedup_tag"])
            rec["secret"] = ""
            rec["dedup_tag"] = ""
            rec["masked_hint"] = "revoked"
            rec["overlap_until"] = None
            if self._inflight.get(credential_id, 0) > 0:
                self._uncertain.add(credential_id)
                rec["uncertain_effect"] = True
        rec["version"] = rec["version"] + 1
        rec["updated_at"] = _now_iso()
        self._log_admin(
            actor_principal=actor_principal,
            action=f"credential.{status}",
            credential_id=credential_id,
            provider=rec["provider"],
            detail=f"Status changed to {status} (v{rec['version']})",
        )
        self._persist(snapshot)
        return self._public_view(rec)

    def delete_credential(
        self, credential_id: str, *, actor_role: str, actor_principal: str = "prn_owner"
    ) -> dict[str, Any]:
        self._require_owner(actor_role)
        rec = self._records.get(credential_id)
        if not rec:
            raise KeyError("credential_not_found")
        provider = rec["provider"]
        snapshot = self._snapshot()
        if rec.get("dedup_tag"):
            self._retired.add(rec["dedup_tag"])
        if self._inflight.get(credential_id, 0) > 0:
            self._uncertain.add(credential_id)
        del self._records[credential_id]
        self._log_admin(
            actor_principal=actor_principal,
            action="credential.deleted",
            credential_id=credential_id,
            provider=provider,
            detail="Credential removed immediately",
        )
        self._persist(snapshot)
        return {
            "deleted": True,
            "credential_id": credential_id,
            "revoked_immediately": True,
            "uncertain_effect": credential_id in self._uncertain,
            "retry_external_effect": False,
        }

    def get_metadata(self, credential_id: str, *, actor_role: str) -> dict[str, Any]:
        """Return one credential's masked metadata. The raw secret is never included."""
        self._require_owner(actor_role)
        rec = self._records.get(credential_id)
        if not rec:
            raise KeyError("credential_not_found")
        return self._public_view(rec)

    def impact_preview(self, credential_id: str, *, actor_role: str) -> dict[str, Any]:
        self._require_owner(actor_role)
        rec = self._records.get(credential_id)
        if not rec:
            raise KeyError("credential_not_found")
        peers = [
            r
            for cid, r in self._records.items()
            if cid != credential_id and r["provider"] == rec["provider"] and r["status"] == "enabled"
        ]
        return {
            "credential_id": credential_id,
            "provider": rec["provider"],
            "project_group": rec["project_group"],
            "affected_models": list(rec.get("models") or []),
            "fallback_credentials_available": len(peers),
            "falls_back_to_local": len(peers) == 0,
            "warning": (
                "No other enabled credential for this provider; traffic falls back to local deterministic engine."
                if len(peers) == 0
                else f"{len(peers)} other enabled credential(s) remain for {rec['provider']}."
            ),
        }

    def list_metadata(
        self,
        *,
        actor_role: str,
        query: str = "",
        provider: str = "",
        status: str = "",
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        self._require_owner(actor_role)
        q = query.strip().lower()
        p = provider.strip().lower()
        st = status.strip().lower()
        items = list(self._records.values())
        if q:
            items = [
                r
                for r in items
                if q in r["label"].lower()
                or q in r["provider"].lower()
                or q in r["project_group"].lower()
                or q in r["credential_id"].lower()
            ]
        if p:
            items = [r for r in items if r["provider"] == p]
        if st:
            items = [r for r in items if r["status"] == st]
        items.sort(key=lambda r: (
            r["provider"], _env_order(r["source"].removeprefix("env:")),
            r["label"], r["credential_id"]
        ))
        total = len(items)
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        page = [self._public_view(r) for r in items[safe_offset : safe_offset + safe_limit]]
        return {
            "items": page,
            "total": total,
            "offset": safe_offset,
            "limit": safe_limit,
            "has_more": safe_offset + len(page) < total,
        }

    def test_credential(
        self,
        credential_id: str,
        *,
        actor_role: str,
        actor_principal: str = "prn_owner",
        simulated_status: int | None = None,
        quota_exhausted: bool = False,
    ) -> dict[str, Any]:
        self._require_owner(actor_role)
        rec = self._records.get(credential_id)
        if not rec:
            raise KeyError("credential_not_found")
        if credential_id in self._uncertain or rec.get("uncertain_effect"):
            return {
                "credential_id": credential_id,
                "provider": rec["provider"],
                "ok": False,
                "status": "uncertain_external_effect",
                "message": "The previous external effect is uncertain. It was not repeated.",
                "latency_ms": 0,
                "secrets_exposed": False,
                "retry_external_effect": False,
            }
        snapshot = self._snapshot()
        started = time.perf_counter()
        raw_secret = rec.get("secret") or ""
        pending_secret = rec.get("pending_secret") or ""
        endpoint = str(rec.get("endpoint") or "").strip()
        if endpoint:
            from vayu_engine.research.search import ResearchSecurityError, validate_research_url

            try:
                validate_research_url(endpoint, resolve_dns=True)
            except ResearchSecurityError:
                msg = "Custom provider endpoint is blocked. The credential was not transmitted."
                scrubbed = redact_secrets(msg, [raw_secret, pending_secret])
                self._log_admin(
                    actor_principal=actor_principal,
                    action="credential.tested",
                    credential_id=credential_id,
                    provider=rec["provider"],
                    detail=scrubbed,
                )
                return {
                    "credential_id": credential_id,
                    "provider": rec["provider"],
                    "ok": False,
                    "status": "private_endpoint_blocked",
                    "message": scrubbed,
                    "latency_ms": 0,
                    "secrets_exposed": False,
                    "retry_external_effect": False,
                }
        if rec["status"] not in {"enabled", "disabled"} or not raw_secret:
            msg = f"Credential {credential_id} is {rec['status']} and cannot be used."
            ok = False
            status = rec["status"]
        elif pending_secret and simulated_status is not None and simulated_status >= 400:
            self._clear_pending(rec)
            ok = False
            status = "rotation_rejected"
            msg = (
                f"Replacement credential for {rec['provider']} failed validation. "
                "The previous working credential was kept."
            )
        elif pending_secret and simulated_status == 200:
            self._promote_pending(rec)
            raw_secret = rec.get("secret") or ""
            ok = False
            status = "rotation_validated"
            msg = (
                f"Replacement credential for {rec['provider']} was accepted offline. "
                "No paid API call executed."
            )
        elif pending_secret:
            ok = False
            status = "rotation_pending"
            msg = (
                f"Replacement credential for {rec['provider']} is waiting for validation. "
                "The previous working credential remains active."
            )
        elif simulated_status is not None and simulated_status >= 400:
            ok = False
            if simulated_status == 401:
                status = "invalid_credentials"
                rec["status"] = "disabled"
                msg = f"Provider authentication failed for {rec['provider']}. The credential was disabled."
            elif simulated_status == 403:
                status = "entitlement_denied"
                msg = (
                    f"Provider entitlement denied for {rec['provider']}. "
                    "This is not a model failure or a routing success."
                )
            elif simulated_status == 404:
                status = "unsupported_model"
                msg = f"Provider reported an unsupported model for {rec['provider']}."
            elif simulated_status == 429 and quota_exhausted:
                status = "quota_exhausted"
                msg = (
                    f"Shared quota exhausted for {rec['provider']}. "
                    "This is not an authentication failure."
                )
            elif simulated_status == 429:
                status = "rate_limited"
                msg = f"Provider rate limited the check for {rec['provider']}."
            elif simulated_status in (502, 503, 504):
                status = "service_unavailable"
                msg = f"Provider unavailable for {rec['provider']}."
            elif simulated_status == 408:
                status = "timeout"
                msg = f"Provider check timed out for {rec['provider']}."
            elif simulated_status == 400:
                status = "malformed_response"
                msg = (
                    f"Provider rejected the check as malformed for {rec['provider']}. "
                    "This is not an authentication failure."
                )
            elif 500 <= simulated_status <= 599:
                status = "service_unavailable"
                msg = (
                    f"Provider returned a server error for {rec['provider']}. "
                    "This is not an authentication failure."
                )
            else:
                status = "malformed_response"
                msg = (
                    f"Provider check returned an unclassified client error for {rec['provider']}. "
                    "This is not an authentication failure."
                )
        else:
            msg = f"Offline validation passed for {rec['provider']} ({rec['masked_hint']}); no paid API call executed."
            ok = False
            status = "configured_unverified"
        scrubbed = redact_secrets(msg, [raw_secret, pending_secret])
        self._log_admin(
            actor_principal=actor_principal,
            action="credential.tested",
            credential_id=credential_id,
            provider=rec["provider"],
            detail=scrubbed,
        )
        self._persist(snapshot)
        return {
            "credential_id": credential_id,
            "provider": rec["provider"],
            "ok": ok,
            "status": status,
            "message": scrubbed,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "secrets_exposed": False,
        }

    def export_metadata_backup(self, *, actor_role: str) -> dict[str, Any]:
        """Export metadata only (zero raw secrets, zero dedup tags)."""
        self._require_owner(actor_role)
        return {
            "schema_version": 1,
            "exported_at": _now_iso(),
            "contains_secrets": False,
            "records": [self._public_view(r) for r in self._records.values()],
        }

    def restore_metadata_backup(
        self, backup: dict[str, Any], *, actor_role: str, actor_principal: str = "prn_owner"
    ) -> dict[str, Any]:
        self._require_owner(actor_role)
        if not isinstance(backup, dict) or backup.get("schema_version") != 1:
            raise VaultError("invalid_backup_schema")
        records = backup.get("records")
        if not isinstance(records, list):
            raise VaultError("invalid_backup_records")
        if len(records) > BACKUP_RECORD_LIMIT:
            raise VaultError("backup_too_large")
        snapshot = self._snapshot()
        restored = 0
        for item in records:
            if not isinstance(item, dict):
                continue
            cid = str(item.get("credential_id") or "").strip()
            prov = str(item.get("provider") or "").strip().lower()
            if not cid or prov not in KNOWN_PROVIDERS:
                continue
            if cid in self._records:
                continue
            now = _now_iso()
            self._records[cid] = {
                "credential_id": cid,
                "provider": prov,
                "label": str(item.get("label") or cid)[:80],
                "project_group": str(item.get("project_group") or "default")[:64],
                "quota_identity": str(item.get("quota_identity") or "unknown")[:64],
                "status": "disabled",
                "source": "restored_metadata",
                "masked_hint": "reentry_required",
                "dedup_tag": "",
                "secret": "",
                "version": int(item.get("version") or 1),
                "reentry_required": True,
                "overlap_until": None,
                "models": list(item.get("models") or [])[:20],
                "created_at": str(item.get("created_at") or now),
                "updated_at": now,
            }
            restored += 1
        self._log_admin(
            actor_principal=actor_principal,
            action="vault.metadata_restored",
            detail=f"Restored {restored} metadata entries requiring secret re-entry",
        )
        self._persist(snapshot)
        return {"restored": restored, "reentry_required": True}

    def admin_audit(self, *, actor_role: str, limit: int = 100) -> list[dict[str, Any]]:
        self._require_owner(actor_role)
        safe_limit = max(1, min(limit, 500))
        return list(reversed(list(self._audit)[-safe_limit:]))

    def quota_scope(self, provider: str) -> tuple[str, str]:
        """Return the shared project group for enabled keys. Mixed groups stay unknown."""
        names = {provider}
        if provider in {"openai", "openai_compatible"}:
            names.update({"openai", "openai_compatible"})
        groups = {
            str(rec.get("project_group") or "default")
            for rec in self._records.values()
            if rec["provider"] in names and rec["status"] == "enabled" and rec.get("secret")
        }
        if len(groups) == 1:
            return next(iter(groups)), "known"
        if not groups:
            return "local", "known"
        return f"unknown:{provider}", "unknown"

    def disable_enabled_provider(self, provider: str) -> int:
        """Disable enabled credentials for one provider after an authentication failure."""
        prov = provider.strip().lower()
        if prov in {"openai", "openai_compatible"}:
            targets = {"openai", "openai_compatible"}
        else:
            targets = {prov}
        changed = 0
        with self._lock:
            snapshot = self._snapshot()
            for rec in self._records.values():
                if rec["provider"] in targets and rec["status"] == "enabled":
                    rec["status"] = "disabled"
                    changed += 1
            if changed:
                self._persist(snapshot)
        return changed

    def has_enabled_provider(self, provider: str) -> bool:
        return any(
            r["provider"] == provider and r["status"] == "enabled" and bool(r.get("secret"))
            for r in self._records.values()
        )

    def get_enabled_secret(self, provider: str) -> str | None:
        """Internal server-side secret lookup for authorized adapters.

        Never serialize the return value into API responses, logs, or audit records.
        """
        prov = provider.strip().lower()
        for rec in sorted(self._records.values(), key=lambda r: _env_order(r["source"].removeprefix("env:"))):
            if rec["provider"] == prov and rec["status"] == "enabled" and rec.get("secret"):
                return str(rec["secret"])
        return None
