"""Controlled Tool and App Integration Layer for Vayu.

All tool executions operate inside `SandboxExecutor` boundaries and respect
user-granted permissions in `MemoryStore`.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vayu_engine.desktop.broker import DesktopBroker, DesktopStopped, DesktopUnavailable
from vayu_engine.models.memory import MemoryStore
from vayu_engine.sandbox.executor import SandboxExecutor, SandboxResult
from vayu_engine.tools.reminder_time import ReminderTimeError, reminder_utc

_ZONED_WHEN = re.compile(
    r"^(?P<local>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?)\s+(?P<zone>[A-Za-z0-9_+\-/]+)$"
)


def calendar_when_fields(when: str) -> dict[str, str]:
    """Keep the requested local display and store one UTC instant when a zone is named."""
    text = (when or "").strip()
    match = _ZONED_WHEN.fullmatch(text)
    if match is None:
        return {"when": text}
    local = match.group("local")
    zone = match.group("zone")
    return {
        "when": text,
        "when_local": local,
        "timezone": zone,
        "when_utc": reminder_utc(local, zone),
    }


@dataclass
class ToolExecutionResult:
    success: bool
    summary: str
    reversible: bool = False
    reversal_fn: Callable[[], str] | None = None
    artifacts: dict[str, Any] = field(default_factory=dict)
    # The step was handed to a PC. Its real result arrives later.
    pending: bool = False
    pc_id: str | None = None
    # The person stopped it on the PC before it ran.
    stopped: bool = False


class ToolRegistry:
    """Registry of safe, policy-mediated capability adapters."""

    def __init__(
        self,
        sandbox: SandboxExecutor,
        memory: MemoryStore,
        data_dir: Path | None = None,
        allowed_hosts: tuple[str, ...] = (),
    ) -> None:
        self.sandbox = sandbox
        self.memory = memory
        self.data_dir = data_dir
        self.allowed_hosts = allowed_hosts
        self.account_sandboxes: dict[str, SandboxExecutor] = {}
        self.calendar_events: dict[str, dict[str, Any]] = {}
        self.sent_messages: list[dict[str, Any]] = []
        self.desktop = DesktopBroker()
        self.current_device_id: str | None = None

    def sandbox_for_account(self, account_id: str = "owner") -> SandboxExecutor:
        """Owner keeps the historical sandbox. Other accounts get a separate jail."""
        account = (account_id or "owner").strip() or "owner"
        if account == "owner" or self.data_dir is None:
            return self.sandbox
        cached = self.account_sandboxes.get(account)
        if cached is not None:
            return cached
        digest = hashlib.sha256(account.encode("utf-8")).hexdigest()
        root = self.data_dir / "sandbox_accounts" / digest
        box = SandboxExecutor(
            workspace_dir=root / "workspace",
            trash_dir=root / "trash",
            allowed_hosts=self.allowed_hosts or self.sandbox.allowed_hosts,
        )
        self.account_sandboxes[account] = box
        return box

    def _require_permission(self, permission_id: str, account_id: str = "owner") -> None:
        if not self.memory.permission_granted(permission_id, account_id, self.current_device_id):
            raise PermissionError(
                f"Permission '{permission_id}' is not granted. Enable it in Settings & Permissions."
            )

    def run_on_desktop(
        self,
        *,
        account_id: str,
        task_id: str,
        step_id: str,
        action: str,
        params: dict[str, Any],
        authorised_at: float | None = None,
        only: str | None = None,
    ) -> ToolExecutionResult:
        self._require_permission("desktop.control", account_id)
        try:
            job = self.desktop.enqueue(
                account_id=account_id,
                task_id=task_id,
                step_id=step_id,
                action=action,
                params=params,
                authorised_at=authorised_at,
                only=only,
            )
        except DesktopUnavailable as exc:
            return ToolExecutionResult(False, str(exc), stopped=isinstance(exc, DesktopStopped))
        return ToolExecutionResult(True, "Waiting for your PC.", pending=True, pc_id=job.pc_id)

    def send_message(
        self,
        *,
        recipient: str,
        channel: str,
        body: str,
        account_id: str = "owner",
    ) -> ToolExecutionResult:
        self._require_permission("apps.messaging", account_id)
        matches = self.memory.find_contacts(recipient, account_id=account_id)
        if len(matches) != 1 or not matches[0].handle.strip():
            return ToolExecutionResult(False, "Recipient identity is not verified. Nothing sent.")
        return ToolExecutionResult(False, "Messaging provider unavailable. Nothing sent.")

    def create_calendar_event(
        self,
        *,
        title: str,
        when: str,
        duration_minutes: int = 30,
        attendees: list[str] | None = None,
        account_id: str = "owner",
    ) -> ToolExecutionResult:
        self._require_permission("calendar.events", account_id)
        try:
            when_fields = calendar_when_fields(when)
        except ReminderTimeError as exc:
            return ToolExecutionResult(
                success=False,
                summary=f"Calendar time rejected: {exc.code}. Nothing stored.",
            )
        event_id = f"evt_{uuid.uuid4().hex[:10]}"
        event = {
            "event_id": event_id,
            "account_id": account_id,
            "title": title,
            "duration_minutes": duration_minutes,
            "attendees": attendees or [],
            **when_fields,
        }
        self.calendar_events[event_id] = event

        def undo() -> str:
            self.calendar_events.pop(event_id, None)
            return f"Removed calendar event '{title}'."

        return ToolExecutionResult(
            success=True,
            summary=f"Saved in Vayu’s temporary calendar only: '{title}' at {when}.",
            reversible=True,
            reversal_fn=undo,
            artifacts=event,
        )

    def delete_calendar_event(self, event_id: str, account_id: str = "owner") -> ToolExecutionResult:
        existing = self.calendar_events.get(event_id)
        if existing is None or existing.get("account_id", "owner") != account_id:
            return ToolExecutionResult(
                success=False,
                summary=f"Calendar event '{event_id}' was not found.",
            )
        self._require_permission("calendar.events", account_id)
        self.calendar_events.pop(event_id, None)

        def undo() -> str:
            self.calendar_events[event_id] = existing
            return f"Restored calendar event '{existing['title']}'."

        return ToolExecutionResult(
            success=True,
            summary=f"Removed calendar event '{existing['title']}'.",
            reversible=True,
            reversal_fn=undo,
            artifacts=existing,
        )

    def organize_files(
        self,
        *,
        moves: list[tuple[str, str]],
        account_id: str = "owner",
    ) -> ToolExecutionResult:
        self._require_permission("files.sandbox", account_id)
        sandbox = self.sandbox_for_account(account_id)
        if not moves:
            return ToolExecutionResult(False, "No file moves specified. Nothing changed.")
        completed: list[SandboxResult] = []
        failures: list[str] = []

        for src, dst in moves:
            res = sandbox.execute_with_retry(lambda s=src, d=dst: sandbox.move_file(s, d))
            if res.success:
                completed.append(res)
            else:
                failures.append(res.message)

        def undo_all() -> str:
            notes: list[str] = []
            for item in reversed(completed):
                if item.reversal_fn:
                    notes.append(item.reversal_fn())
            return " ".join(notes) if notes else "No file moves to reverse."

        if not completed and failures:
            return ToolExecutionResult(
                success=False,
                summary=f"Could not organize files: {failures[0]}",
            )

        partial_note = f" ({len(failures)} skipped)" if failures else ""
        return ToolExecutionResult(
            success=True,
            summary=f"Organized {len(completed)} file(s){partial_note}.",
            reversible=bool(completed),
            reversal_fn=undo_all if completed else None,
            artifacts={"moved_count": len(completed), "failures": failures},
        )

    def create_sandbox_note(
        self, *, relative_path: str, content: str, account_id: str = "owner"
    ) -> ToolExecutionResult:
        self._require_permission("files.sandbox", account_id)
        sandbox = self.sandbox_for_account(account_id)
        res = sandbox.execute_with_retry(lambda: sandbox.write_file(relative_path, content))
        return ToolExecutionResult(
            success=res.success,
            summary=res.message,
            reversible=res.reversible,
            reversal_fn=res.reversal_fn,
            artifacts=res.data or {},
        )

    def delete_sandbox_file(
        self, *, relative_path: str, account_id: str = "owner"
    ) -> ToolExecutionResult:
        self._require_permission("files.sandbox", account_id)
        sandbox = self.sandbox_for_account(account_id)
        res = sandbox.execute_with_retry(lambda: sandbox.soft_delete_file(relative_path))
        return ToolExecutionResult(
            success=res.success,
            summary=res.message,
            reversible=res.reversible,
            reversal_fn=res.reversal_fn,
            artifacts=res.data or {},
        )

    def list_sandbox_files(
        self, relative_dir: str = ".", account_id: str = "owner"
    ) -> ToolExecutionResult:
        self._require_permission("files.sandbox", account_id)
        res = self.sandbox_for_account(account_id).list_files(relative_dir)
        return ToolExecutionResult(
            success=res.success,
            summary=res.message,
            reversible=False,
            artifacts=res.data or {},
        )

    def read_sandbox_file(
        self, *, relative_path: str, account_id: str = "owner"
    ) -> ToolExecutionResult:
        self._require_permission("files.sandbox", account_id)
        res = self.sandbox_for_account(account_id).read_file(relative_path)
        return ToolExecutionResult(
            success=res.success,
            summary=res.message,
            reversible=False,
            artifacts=res.data or {},
        )

    def browse_research(self, *, url: str, account_id: str = "owner") -> ToolExecutionResult:
        self._require_permission("browser.research", account_id)
        validated = self.sandbox.validate_url(url)
        return ToolExecutionResult(
            success=True,
            summary=f"Address checked only. No page fetched: {validated}",
            reversible=False,
            artifacts={"url": validated, "allowlisted": True},
        )
