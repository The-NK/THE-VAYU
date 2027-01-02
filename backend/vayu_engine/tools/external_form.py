"""Approval-bound synthetic external form submission.

The only destination is a local test outbox. Preview never sends. A submit
requires the matching approval digest and writes one receipt. A changed
recipient or body, an expired confirmation, or a cancel leaves the outbox
unchanged.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

DESTINATION = "test-outbox"


class ExternalFormError(ValueError):
    """Raised when a synthetic submission is refused."""

    def __init__(self, code: str, preview: dict[str, Any] | None = None) -> None:
        super().__init__(code)
        self.preview = preview


class ExternalFormGate:
    """Durable preview, approval, cancel, and test-outbox receipts."""

    def __init__(self, path: Path, cipher: Fernet, *, now=time.time) -> None:
        self.path = path
        self.cipher = cipher
        self.now = now
        self._lock = threading.Lock()
        self._plans: dict[str, dict[str, Any]] = {}
        self._outbox: list[dict[str, Any]] = []
        self._load()

    def preview(
        self,
        *,
        account_id: str,
        recipient: str,
        contents: str,
        ttl_seconds: int = 300,
    ) -> dict[str, Any]:
        recipient, contents = self._clean(recipient, contents)
        if ttl_seconds < 0 or ttl_seconds > 3600:
            raise ExternalFormError("invalid_ttl")
        with self._lock:
            plan_id = f"frm_{uuid.uuid4().hex[:12]}"
            plan = self._new_plan(account_id, plan_id, recipient, contents, revision=1, ttl_seconds=ttl_seconds)
            self._plans[plan_id] = plan
            self._save()
            return self._public(plan)

    def revise(
        self,
        *,
        account_id: str,
        plan_id: str,
        recipient: str,
        contents: str,
        ttl_seconds: int = 300,
    ) -> dict[str, Any]:
        recipient, contents = self._clean(recipient, contents)
        with self._lock:
            plan = self._owned(account_id, plan_id)
            if plan["status"] != "pending_approval":
                raise ExternalFormError("plan_not_pending")
            plan.update(
                self._new_plan(
                    account_id,
                    plan_id,
                    recipient,
                    contents,
                    revision=int(plan["revision"]) + 1,
                    ttl_seconds=ttl_seconds,
                )
            )
            self._save()
            return self._public(plan)

    def submit(
        self,
        *,
        account_id: str,
        plan_id: str,
        approval_id: str | None,
        approval_digest: str | None,
    ) -> dict[str, Any]:
        with self._lock:
            plan = self._owned(account_id, plan_id)
            if plan["status"] == "cancelled":
                raise ExternalFormError("approval_cancelled")
            if plan["status"] == "submitted":
                raise ExternalFormError("approval_already_consumed")
            if not approval_id or not approval_digest:
                raise ExternalFormError("approval_required")
            if self.now() >= float(plan["expires_at"]):
                fresh = self._new_plan(
                    account_id,
                    plan_id,
                    plan["recipient"],
                    plan["contents"],
                    revision=int(plan["revision"]) + 1,
                    ttl_seconds=300,
                )
                plan.update(fresh)
                self._save()
                raise ExternalFormError("approval_expired", self._public(plan))
            if approval_id != plan["approval_id"] or approval_digest != plan["approval_digest"]:
                raise ExternalFormError("stale_approval", self._public(plan))
            receipt = {
                "receipt_id": f"rcp_{uuid.uuid4().hex[:12]}",
                "account_id": account_id,
                "plan_id": plan_id,
                "recipient": plan["recipient"],
                "contents": plan["contents"],
                "destination": DESTINATION,
                "approval_digest": plan["approval_digest"],
                "revision": plan["revision"],
            }
            self._outbox.append(receipt)
            plan["status"] = "submitted"
            plan["receipt_id"] = receipt["receipt_id"]
            self._save()
            return {
                "status": "submitted",
                "sent": True,
                "receipt": dict(receipt),
                "outbox_count": self._count(account_id),
            }

    def cancel(self, *, account_id: str, plan_id: str) -> dict[str, Any]:
        with self._lock:
            plan = self._owned(account_id, plan_id)
            if plan["status"] == "submitted":
                raise ExternalFormError("already_submitted")
            plan["status"] = "cancelled"
            self._save()
            return {
                "plan_id": plan_id,
                "status": "cancelled",
                "sent": False,
                "outbox_count": self._count(account_id),
            }

    def resume(self, *, account_id: str, plan_id: str) -> dict[str, Any]:
        with self._lock:
            plan = self._owned(account_id, plan_id)
            if plan["status"] == "cancelled":
                return {
                    "plan_id": plan_id,
                    "status": "cancelled",
                    "sent": False,
                    "resumed": False,
                    "outbox_count": self._count(account_id),
                }
            if plan["status"] == "submitted":
                return {
                    "plan_id": plan_id,
                    "status": "submitted",
                    "sent": True,
                    "resumed": False,
                    "receipt_id": plan.get("receipt_id"),
                    "outbox_count": self._count(account_id),
                }
            return {
                "plan_id": plan_id,
                "status": "pending_approval",
                "sent": False,
                "resumed": True,
                "approval_digest": plan["approval_digest"],
                "outbox_count": self._count(account_id),
            }

    def outbox(self, *, account_id: str) -> dict[str, Any]:
        with self._lock:
            rows = [dict(item) for item in self._outbox if item["account_id"] == account_id]
            return {"destination": DESTINATION, "count": len(rows), "receipts": rows}

    def _clean(self, recipient: str, contents: str) -> tuple[str, str]:
        clean_recipient = (recipient or "").strip()
        clean_contents = (contents or "").strip()
        if not clean_recipient or not clean_contents:
            raise ExternalFormError("recipient_and_contents_required")
        if len(clean_recipient) > 120 or len(clean_contents) > 1500:
            raise ExternalFormError("submission_too_long")
        return clean_recipient, clean_contents

    def _new_plan(
        self,
        account_id: str,
        plan_id: str,
        recipient: str,
        contents: str,
        *,
        revision: int,
        ttl_seconds: int,
    ) -> dict[str, Any]:
        approval_id = f"apr_{uuid.uuid4().hex[:12]}"
        digest = self._digest(account_id, plan_id, recipient, contents, revision)
        return {
            "plan_id": plan_id,
            "account_id": account_id,
            "recipient": recipient,
            "contents": contents,
            "destination": DESTINATION,
            "revision": revision,
            "approval_id": approval_id,
            "approval_digest": digest,
            "expires_at": self.now() + ttl_seconds,
            "status": "pending_approval",
            "receipt_id": None,
        }

    def _digest(self, account_id: str, plan_id: str, recipient: str, contents: str, revision: int) -> str:
        payload = {
            "account_id": account_id,
            "plan_id": plan_id,
            "recipient": recipient,
            "contents": contents,
            "destination": DESTINATION,
            "revision": revision,
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

    def _owned(self, account_id: str, plan_id: str) -> dict[str, Any]:
        plan = self._plans.get(plan_id)
        if plan is None or plan.get("account_id") != account_id:
            raise KeyError("form_plan_not_found")
        return plan

    def _public(self, plan: dict[str, Any]) -> dict[str, Any]:
        return {
            "plan_id": plan["plan_id"],
            "approval_id": plan["approval_id"],
            "approval_digest": plan["approval_digest"],
            "recipient": plan["recipient"],
            "contents": plan["contents"],
            "destination": plan["destination"],
            "revision": plan["revision"],
            "status": plan["status"],
            "sent": False,
            "explanation": "Synthetic external submission waits for this approval. Nothing has been sent.",
        }

    def _count(self, account_id: str) -> int:
        return len([item for item in self._outbox if item["account_id"] == account_id])

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = self.cipher.decrypt(self.path.read_bytes())
            payload = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError, json.JSONDecodeError, InvalidToken) as exc:
            raise RuntimeError("external_form_store_unreadable") from exc
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise RuntimeError("external_form_store_unreadable")
        plans = payload.get("plans") or {}
        outbox = payload.get("outbox") or []
        if not isinstance(plans, dict) or not isinstance(outbox, list):
            raise TypeError("external_form_store_unreadable")
        self._plans = plans
        self._outbox = outbox

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema_version": 1, "plans": self._plans, "outbox": self._outbox}
        encrypted = self.cipher.encrypt(json.dumps(payload, sort_keys=True).encode("utf-8"))
        temporary = self.path.with_suffix(".tmp")
        temporary.write_bytes(encrypted)
        os.replace(temporary, self.path)
