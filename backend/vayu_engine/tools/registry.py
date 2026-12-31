"""Controlled Tool and App Integration Layer for Vayu.

All tool executions operate inside `SandboxExecutor` boundaries and respect
user-granted permissions in `MemoryStore`.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from vayu_engine.desktop.broker import DesktopBroker, DesktopStopped, DesktopUnavailable
from vayu_engine.models.memory import MemoryStore
from vayu_engine.sandbox.executor import SandboxExecutor, SandboxResult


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

    def __init__(self, sandbox: SandboxExecutor, memory: MemoryStore) -> None:
        self.sandbox = sandbox
        self.memory = memory
        self.calendar_events: dict[str, dict[str, Any]] = {}
        self.sent_messages: list[dict[str, Any]] = []
        self.desktop = DesktopBroker()

    def _require_permission(self, permission_id: str) -> None:
        grant = self.memory.permissions.get(permission_id)
        if grant is None or not grant.granted:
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
        self._require_permission("desktop.control")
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
        return ToolExecutionResult(True, "Waiting for your PC.", pending=True, pc_id=job.device_id)

    def send_message(
        self,
        *,
        recipient: str,
        channel: str,
        body: str,
    ) -> ToolExecutionResult:
        self._require_permission("apps.messaging")
        return ToolExecutionResult(False, "Messaging provider unavailable. Nothing sent.")

    def create_calendar_event(
        self,
        *,
        title: str,
        when: str,
        duration_minutes: int = 30,
        attendees: list[str] | None = None,
    ) -> ToolExecutionResult:
        self._require_permission("calendar.events")
        event_id = f"evt_{uuid.uuid4().hex[:10]}"
        event = {
            "event_id": event_id,
            "title": title,
            "when": when,
            "duration_minutes": duration_minutes,
            "attendees": attendees or [],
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

    def delete_calendar_event(self, event_id: str) -> ToolExecutionResult:
        self._require_permission("calendar.events")
        existing = self.calendar_events.pop(event_id, None)
        if existing is None:
            return ToolExecutionResult(
                success=False,
                summary=f"Calendar event '{event_id}' was not found.",
            )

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
    ) -> ToolExecutionResult:
        self._require_permission("files.sandbox")
        if not moves:
            return ToolExecutionResult(False, "No file moves specified. Nothing changed.")
        completed: list[SandboxResult] = []
        failures: list[str] = []

        for src, dst in moves:
            res = self.sandbox.execute_with_retry(lambda s=src, d=dst: self.sandbox.move_file(s, d))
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

    def create_sandbox_note(self, *, relative_path: str, content: str) -> ToolExecutionResult:
        self._require_permission("files.sandbox")
        res = self.sandbox.execute_with_retry(
            lambda: self.sandbox.write_file(relative_path, content)
        )
        return ToolExecutionResult(
            success=res.success,
            summary=res.message,
            reversible=res.reversible,
            reversal_fn=res.reversal_fn,
            artifacts=res.data or {},
        )

    def delete_sandbox_file(self, *, relative_path: str) -> ToolExecutionResult:
        self._require_permission("files.sandbox")
        res = self.sandbox.execute_with_retry(lambda: self.sandbox.soft_delete_file(relative_path))
        return ToolExecutionResult(
            success=res.success,
            summary=res.message,
            reversible=res.reversible,
            reversal_fn=res.reversal_fn,
            artifacts=res.data or {},
        )

    def list_sandbox_files(self, relative_dir: str = ".") -> ToolExecutionResult:
        self._require_permission("files.sandbox")
        res = self.sandbox.list_files(relative_dir)
        return ToolExecutionResult(
            success=res.success,
            summary=res.message,
            reversible=False,
            artifacts=res.data or {},
        )

    def read_sandbox_file(self, *, relative_path: str) -> ToolExecutionResult:
        self._require_permission("files.sandbox")
        res = self.sandbox.read_file(relative_path)
        return ToolExecutionResult(
            success=res.success,
            summary=res.message,
            reversible=False,
            artifacts=res.data or {},
        )

    def browse_research(self, *, url: str) -> ToolExecutionResult:
        self._require_permission("browser.research")
        validated = self.sandbox.validate_url(url)
        return ToolExecutionResult(
            success=True,
            summary=f"Address checked only. No page fetched: {validated}",
            reversible=False,
            artifacts={"url": validated, "allowlisted": True},
        )
