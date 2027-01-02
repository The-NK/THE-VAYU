"""Append-only Audit Logger with reversal tracking for Vayu.

Every action evaluated or executed by Vayu — including blocked attempts —
is written to an immutable JSONL audit log so the user always knows what
Vayu did, why it did it, and whether it can be undone.
"""

from __future__ import annotations

import uuid
from collections import deque
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from vayu_engine.safety.policy_engine import PolicyVerdict, RiskLevel


class AuditOutcome(str, Enum):
    EXECUTED = "executed"
    BLOCKED = "blocked"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    CANCELLED = "cancelled"
    FAILED = "failed"
    REVERSED = "reversed"


class AuditEntry(BaseModel):
    entry_id: str = Field(default_factory=lambda: f"aud_{uuid.uuid4().hex[:12]}")
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    session_id: str
    device: str = "android"
    action_type: str
    summary: str
    verdict: PolicyVerdict
    risk_level: RiskLevel
    rule_id: str
    outcome: AuditOutcome
    reason: str
    reversible: bool = False
    reversal_token: str | None = None
    reversed_at: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    account_id: str = "owner"


class AuditLogger:
    """Thread-safe append-only JSONL audit logger with in-memory reversal registry."""

    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._reversers: dict[str, Callable[[], str]] = {}

    def record(
        self,
        *,
        session_id: str,
        device: str,
        action_type: str,
        summary: str,
        verdict: PolicyVerdict,
        risk_level: RiskLevel,
        rule_id: str,
        outcome: AuditOutcome,
        reason: str,
        reversible: bool = False,
        reversal_fn: Callable[[], str] | None = None,
        metadata: dict[str, Any] | None = None,
        account_id: str = "owner",
        persist_metadata: bool = False,
    ) -> AuditEntry:
        reversal_token = None
        if reversible and reversal_fn is not None:
            reversal_token = f"rev_{uuid.uuid4().hex[:12]}"
            if len(self._reversers) >= 1000:
                self._reversers.pop(next(iter(self._reversers)))
            self._reversers[reversal_token] = reversal_fn

        entry = AuditEntry(
            session_id=session_id,
            device=device,
            action_type=action_type,
            summary=summary,
            verdict=verdict,
            risk_level=risk_level,
            rule_id=rule_id,
            outcome=outcome,
            reason=reason,
            reversible=reversible and reversal_token is not None,
            reversal_token=reversal_token,
            metadata=self._redact_sensitive(metadata or {}),
            account_id=account_id or "owner",
        )
        with self.log_path.open("a", encoding="utf-8") as fh:
            safe = entry.model_copy(
                update={
                    "session_id": "owner",
                    "summary": action_type.replace("_", " "),
                    "reason": rule_id,
                    "metadata": entry.metadata if persist_metadata else {},
                    "account_id": account_id or "owner",
                }
            )
            fh.write(safe.model_dump_json() + "\n")
        return entry

    def list_entries(self, limit: int = 100, account_id: str | None = None) -> list[AuditEntry]:
        if not self.log_path.exists():
            return []
        entries: list[AuditEntry] = []
        window = None if account_id is not None else limit
        with self.log_path.open("r", encoding="utf-8") as fh:
            lines = fh if window is None else deque(fh, maxlen=window)
            for line in lines:
                line = line.strip()
                if line:
                    entries.append(AuditEntry.model_validate_json(line))
        # Append reversal status overlay from reversal events
        reversed_tokens = {
            e.reversal_token: e.timestamp
            for e in entries
            if e.outcome == AuditOutcome.REVERSED and e.reversal_token
        }
        for e in entries:
            if (
                e.reversal_token
                and e.reversal_token in reversed_tokens
                and e.outcome != AuditOutcome.REVERSED
            ):
                e.reversed_at = reversed_tokens[e.reversal_token]
                e.reversible = False
            if e.reversal_token not in self._reversers:
                e.reversible = False
        visible = entries if account_id is None else [e for e in entries if e.account_id == account_id]
        return list(reversed(visible[-limit:]))

    def reverse_action(self, entry_id: str) -> AuditEntry:
        entries = self.list_entries(limit=1000)
        target = next((e for e in entries if e.entry_id == entry_id), None)
        if target is None:
            raise KeyError(f"Audit entry '{entry_id}' not found.")
        if not target.reversible or not target.reversal_token:
            raise ValueError(f"Audit entry '{entry_id}' is not reversible.")
        if target.reversed_at is not None:
            raise ValueError(f"Audit entry '{entry_id}' has already been reversed.")

        reverser = self._reversers.get(target.reversal_token)
        if reverser is None:
            raise RuntimeError(
                "Reversal handler unavailable across process restart for this action."
            )

        reverser()
        self._reversers.pop(target.reversal_token)
        reversal_entry = AuditEntry(
            session_id=target.session_id,
            device=target.device,
            account_id=target.account_id,
            action_type=f"reverse:{target.action_type}",
            summary="Reversed " + target.action_type,
            verdict=PolicyVerdict.ALLOW,
            risk_level=RiskLevel.LOW,
            rule_id="AUDIT_REVERSAL",
            outcome=AuditOutcome.REVERSED,
            reason=f"Reversed action {target.entry_id}",
            reversible=False,
            reversal_token=target.reversal_token,
            metadata={"reversed_entry_id": target.entry_id},
        )
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(reversal_entry.model_dump_json() + "\n")
        return reversal_entry

    @staticmethod
    def _redact_sensitive(metadata: dict[str, Any]) -> dict[str, Any]:
        sensitive_keys = {"password", "token", "secret", "api_key", "otp", "pin", "cvv", "authorization"}
        cleaned: dict[str, Any] = {}
        for k, v in metadata.items():
            if any(sk in k.lower() for sk in sensitive_keys):
                cleaned[k] = "[REDACTED]"
            elif isinstance(v, str):
                cleaned[k] = redact_text(v)
            else:
                cleaned[k] = v
        return cleaned


def redact_text(raw: str) -> str:
    """Redact credentials, bearer tokens, card numbers, emails, and phones from log strings."""
    import re

    text = raw
    text = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._\-+/=]{8,}", r"\1[REDACTED]", text)
    text = re.sub(
        r"\b(sk_live_|pk_live_|sk-[A-Za-z0-9]|ghp_|AIza)[A-Za-z0-9_\-]{6,}\b",
        "[REDACTED_KEY]",
        text,
    )
    text = re.sub(
        r"(?i)\b(password|passcode|api[ _-]?key|token|secret|otp|pin|cvv)\s*[:=]\s*\S+",
        r"\1=[REDACTED]",
        text,
    )
    text = re.sub(r"\b(?:\d[ -]*?){13,19}\b", "[REDACTED_CARD]", text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[REDACTED_EMAIL]", text)
    text = re.sub(r"(?<!\w)\+?\d[\d \-]{8,14}\d(?!\w)", "[REDACTED_PHONE]", text)
    return text
