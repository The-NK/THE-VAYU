"""Vayu Agent Orchestrator — 12-Step Execution Pipeline.

Implements the end-to-end autonomous agent flow:
1. Receive voice or text input
2. Transcribe (if voice) and normalize
3. Resolve intent using session context + encrypted memory
4. Run deterministic safety & policy checks
5. If hard-blocked -> log, explain calmly, and stop
6. If confirmation required -> pause task, surface preview, wait
7. Generate structured ActionPlan
8. Execute inside sandbox / controlled tool adapters
9. Verify outcome
10. Update memory / check proactive routine suggestions
11. Record immutable audit entry (with reversal token when reversible)
12. Return concise, trustworthy response + optional calm TTS speech plan
"""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from vayu_engine.audit.logger import AuditEntry, AuditLogger, AuditOutcome
from vayu_engine.models.memory import MemoryStore, RoutineSuggestion
from vayu_engine.safety.policy_engine import (
    ActionProposal,
    BlockCategory,
    PolicyDecision,
    PolicyEngine,
    PolicyVerdict,
    RiskLevel,
)
from vayu_engine.sandbox.executor import SandboxViolationError
from vayu_engine.tools.registry import ToolExecutionResult, ToolRegistry
from vayu_engine.voice.pipeline import VoicePipeline


class TaskStatus(str, Enum):
    PLANNING = "planning"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    EXECUTING = "executing"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"
    FAILED = "failed"


class PlannedStep(BaseModel):
    step_id: str = Field(default_factory=lambda: f"stp_{uuid.uuid4().hex[:8]}")
    proposal: ActionProposal
    decision: PolicyDecision
    status: str = "pending"
    result_summary: str | None = None
    audit_entry_id: str | None = None


class TaskSession(BaseModel):
    task_id: str = Field(default_factory=lambda: f"tsk_{uuid.uuid4().hex[:10]}")
    session_id: str
    origin_device: str = "android"
    active_device: str = "android"
    raw_input: str
    normalized_input: str
    status: TaskStatus
    summary: str
    steps: list[PlannedStep] = Field(default_factory=list)
    confirmation_prompt: str | None = None
    block_category: BlockCategory = BlockCategory.NONE
    reversible_entry_ids: list[str] = Field(default_factory=list)
    routine_suggestion: RoutineSuggestion | None = None
    tts_confirmation: dict[str, Any] | None = None
    context_snapshot: dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class AgentOrchestrator:
    """Coordinates intent planning, policy gating, sandboxed execution, and cross-device continuity."""

    def __init__(
        self,
        *,
        policy: PolicyEngine,
        memory: MemoryStore,
        audit: AuditLogger,
        tools: ToolRegistry,
        voice: VoicePipeline,
    ) -> None:
        self.policy = policy
        self.memory = memory
        self.audit = audit
        self.tools = tools
        self.voice = voice
        self.tasks: dict[str, TaskSession] = {}
        self.session_context: dict[str, dict[str, Any]] = {}

    def submit_command(
        self,
        *,
        text: str | None = None,
        audio_bytes: bytes | None = None,
        session_id: str = "default",
        device: str = "android",
        progress=None,
    ) -> TaskSession:
        """Execute steps 1-12 for a voice or text command."""
        contact_names = [c.name for c in self.memory.contacts.values()]

        # Step 1 & 2: Receive and transcribe/normalize
        if audio_bytes is not None:
            voice_res = self.voice.process_audio(audio_bytes, contact_names=contact_names)
            raw_input = voice_res.raw_text
            normalized_input = voice_res.normalized_text
        else:
            raw_input = (text or "").strip()
            normalized_input, _ = self.voice.normalize_utterance(
                raw_input, contact_names=contact_names
            )

        if not normalized_input:
            task = TaskSession(
                session_id=session_id,
                origin_device=device,
                active_device=device,
                raw_input=raw_input,
                normalized_input="",
                status=TaskStatus.FAILED,
                summary="I didn't catch a command. Please speak or type what you'd like Vayu to do.",
            )
            self.tasks[task.task_id] = task
            return task

        # Step 3: Resolve intent using context + memory
        if progress:
            progress("Thinking")
        prior_ctx = self.session_context.get(session_id, {})
        proposals, updated_ctx = self._plan_actions(
            normalized_input=normalized_input,
            raw_input=raw_input,
            prior_ctx=prior_ctx,
        )

        # Step 4: Policy evaluation on every planned step
        planned_steps: list[PlannedStep] = []
        for proposal in proposals:
            decision = self.policy.evaluate(proposal)
            planned_steps.append(PlannedStep(proposal=proposal, decision=decision))

        # Step 5: Hard block check (any blocked step halts the entire plan)
        blocked_step = next(
            (s for s in planned_steps if s.decision.verdict == PolicyVerdict.HARD_BLOCK),
            None,
        )
        if blocked_step is not None:
            entry = self.audit.record(
                session_id=session_id,
                device=device,
                action_type=blocked_step.proposal.action_type,
                summary=blocked_step.proposal.summary,
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=blocked_step.decision.risk_level,
                rule_id=blocked_step.decision.rule_id,
                outcome=AuditOutcome.BLOCKED,
                reason=blocked_step.decision.reason,
                metadata={"raw_input": normalized_input},
            )
            blocked_step.status = "blocked"
            blocked_step.audit_entry_id = entry.entry_id
            task = TaskSession(
                session_id=session_id,
                origin_device=device,
                active_device=device,
                raw_input=raw_input,
                normalized_input=normalized_input,
                status=TaskStatus.BLOCKED,
                summary=blocked_step.decision.reason,
                steps=planned_steps,
                block_category=blocked_step.decision.block_category,
                tts_confirmation=self.voice.prepare_confirmation_speech(
                    blocked_step.decision.reason
                ),
                context_snapshot=updated_ctx,
            )
            self.tasks[task.task_id] = task
            return task

        self.session_context[session_id] = updated_ctx
        # Step 6: Confirmation gate check
        confirm_steps = [
            s for s in planned_steps if s.decision.verdict == PolicyVerdict.REQUIRE_CONFIRMATION
        ]
        if confirm_steps:
            prompts = [s.decision.confirmation_prompt or s.proposal.summary for s in confirm_steps]
            combined_prompt = " ".join(prompts)
            for cs in confirm_steps:
                entry = self.audit.record(
                    session_id=session_id,
                    device=device,
                    action_type=cs.proposal.action_type,
                    summary=cs.proposal.summary,
                    verdict=PolicyVerdict.REQUIRE_CONFIRMATION,
                    risk_level=cs.decision.risk_level,
                    rule_id=cs.decision.rule_id,
                    outcome=AuditOutcome.AWAITING_CONFIRMATION,
                    reason=cs.decision.reason,
                )
                cs.status = "awaiting_confirmation"
                cs.audit_entry_id = entry.entry_id

            task = TaskSession(
                session_id=session_id,
                origin_device=device,
                active_device=device,
                raw_input=raw_input,
                normalized_input=normalized_input,
                status=TaskStatus.AWAITING_CONFIRMATION,
                summary=combined_prompt,
                steps=planned_steps,
                confirmation_prompt=combined_prompt,
                tts_confirmation=self.voice.prepare_confirmation_speech(combined_prompt),
                context_snapshot=updated_ctx,
            )
            self.tasks[task.task_id] = task
            return task

        # Steps 7-12: Execute safe plan immediately
        task = TaskSession(
            session_id=session_id,
            origin_device=device,
            active_device=device,
            raw_input=raw_input,
            normalized_input=normalized_input,
            status=TaskStatus.EXECUTING,
            summary="Executing plan...",
            steps=planned_steps,
            context_snapshot=updated_ctx,
        )
        self.tasks[task.task_id] = task
        return self._execute_task_steps(task, progress)

    def resolve_confirmation(
        self, *, task_id: str, approved: bool, device: str = "desktop"
    ) -> TaskSession:
        """Resume or cancel a paused task from any linked device (Android or Desktop)."""
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' not found.")
        if task.status != TaskStatus.AWAITING_CONFIRMATION:
            raise ValueError(f"Task '{task_id}' is not awaiting confirmation.")

        task.active_device = device
        task.updated_at = datetime.now(UTC).isoformat()

        if not approved:
            for step in task.steps:
                if step.status == "awaiting_confirmation":
                    step.status = "cancelled"
                    self.audit.record(
                        session_id=task.session_id,
                        device=device,
                        action_type=step.proposal.action_type,
                        summary=step.proposal.summary,
                        verdict=step.decision.verdict,
                        risk_level=step.decision.risk_level,
                        rule_id=step.decision.rule_id,
                        outcome=AuditOutcome.CANCELLED,
                        reason="User declined confirmation.",
                    )
            task.status = TaskStatus.CANCELLED
            task.summary = "Cancelled. No external actions were taken."
            task.tts_confirmation = self.voice.prepare_confirmation_speech(task.summary)
            return task

        # Re-evaluate safety invariants before execution (defense in depth:
        # confirmation can satisfy REQUIRE_CONFIRMATION, NEVER HARD_BLOCK).
        for step in task.steps:
            fresh_decision = self.policy.evaluate(step.proposal)
            if fresh_decision.verdict == PolicyVerdict.HARD_BLOCK:
                task.status = TaskStatus.BLOCKED
                task.block_category = fresh_decision.block_category
                task.summary = fresh_decision.reason
                return task

        task.status = TaskStatus.EXECUTING
        return self._execute_task_steps(task)

    def _execute_task_steps(self, task: TaskSession, progress=None) -> TaskSession:
        summaries: list[str] = []
        reversible_ids: list[str] = []
        had_failure = False

        for step in task.steps:
            if had_failure:
                step.status = "skipped"
                continue
            try:
                if progress and not progress("Executing"):
                    step.status = "cancelled"
                    task.status = TaskStatus.CANCELLED
                    task.reversible_entry_ids = reversible_ids
                    task.summary = " ".join([*summaries, "Remaining steps cancelled."])
                    return task
                exec_res = self._dispatch_step(step.proposal)
                outcome = AuditOutcome.EXECUTED if exec_res.success else AuditOutcome.FAILED
                if not exec_res.success:
                    had_failure = True

                entry: AuditEntry = self.audit.record(
                    session_id=task.session_id,
                    device=task.active_device,
                    action_type=step.proposal.action_type,
                    summary=exec_res.summary,
                    verdict=step.decision.verdict,
                    risk_level=step.decision.risk_level,
                    rule_id=step.decision.rule_id,
                    outcome=outcome,
                    reason=step.decision.reason,
                    reversible=exec_res.reversible,
                    reversal_fn=exec_res.reversal_fn,
                    metadata=exec_res.artifacts,
                )
                step.status = "completed" if exec_res.success else "failed"
                step.result_summary = exec_res.summary
                step.audit_entry_id = entry.entry_id
                summaries.append(exec_res.summary)
                if progress:
                    progress(exec_res.summary)
                if entry.reversible:
                    reversible_ids.append(entry.entry_id)

            except (OSError, ValueError) as exc:
                had_failure = True
                err_msg = (
                    str(exc)
                    if isinstance(exc, PermissionError)
                    else "Invalid input or storage unavailable."
                )
                entry = self.audit.record(
                    session_id=task.session_id,
                    device=task.active_device,
                    action_type=step.proposal.action_type,
                    summary=step.proposal.summary,
                    verdict=PolicyVerdict.HARD_BLOCK
                    if isinstance(exc, SandboxViolationError)
                    else step.decision.verdict,
                    risk_level=RiskLevel.HIGH,
                    rule_id="SANDBOX_OR_PERMISSION_GUARD",
                    outcome=AuditOutcome.BLOCKED,
                    reason=err_msg,
                )
                step.status = "blocked"
                step.result_summary = err_msg
                step.audit_entry_id = entry.entry_id
                summaries.append(err_msg)

        # Step 10: Pattern detection for proactive routine suggestion
        suggestion = (
            self.memory.record_pattern(task.normalized_input)
            if not had_failure and self.memory.permissions["memory.patterns"].granted
            else None
        )

        task.status = TaskStatus.FAILED if had_failure else TaskStatus.COMPLETED
        task.summary = " ".join(summaries)
        task.reversible_entry_ids = reversible_ids
        task.routine_suggestion = suggestion
        task.tts_confirmation = self.voice.prepare_confirmation_speech(task.summary)
        task.updated_at = datetime.now(UTC).isoformat()
        return task

    def _dispatch_step(self, proposal: ActionProposal) -> ToolExecutionResult:
        action = proposal.action_type.lower()
        params = proposal.parameters

        if action == "list_events":
            self.tools._require_permission("calendar.events")
            return ToolExecutionResult(
                True,
                " • ".join(
                    f"{e['title']} — {e['when']}" for e in self.tools.calendar_events.values()
                )
                or "No events in this Vayu session.",
            )
        if action == "open_app":
            return self.tools.open_app(
                app_name=proposal.target_app or "App",
                target_package=proposal.target_package,
            )
        if action == "send_message":
            return self.tools.send_message(
                recipient=proposal.recipient or "Unknown",
                channel=proposal.target_app or "WhatsApp",
                body=str(params.get("body", "")),
            )
        if action == "create_event":
            return self.tools.create_calendar_event(
                title=str(params.get("title", "Untitled Event")),
                when=str(params.get("when", "tomorrow 10:00")),
                duration_minutes=int(params.get("duration_minutes", 30)),
                attendees=list(params.get("attendees", [])),
            )
        if action == "delete_event":
            return self.tools.delete_calendar_event(str(params.get("event_id", "")))
        if action == "organize_files":
            moves = [tuple(m) for m in params.get("moves", [])]
            return self.tools.organize_files(moves=moves)
        if action == "create_note":
            return self.tools.create_sandbox_note(
                relative_path=str(params.get("path", "notes/vayu_note.md")),
                content=str(params.get("content", "")),
            )
        if action == "delete_file":
            return self.tools.delete_sandbox_file(
                relative_path=str(params.get("path", proposal.target_path or ""))
            )
        if action == "browse_research":
            return self.tools.browse_research(
                url=str(params.get("url", proposal.target_domain or ""))
            )

        return ToolExecutionResult(
            success=False,
            summary="Unsupported command. Try “Write note buy coffee” or “List events”.",
        )

    # -----------------------------------------------------------------------
    # Deterministic Natural-Language Intent & Follow-Up Planner
    # -----------------------------------------------------------------------
    def _plan_actions(
        self,
        *,
        normalized_input: str,
        raw_input: str,
        prior_ctx: dict[str, Any],
    ) -> tuple[list[ActionProposal], dict[str, Any]]:
        text = normalized_input.strip()
        lower = text.lower()
        ctx = dict(prior_ctx)

        parts = re.split(r"\s+(?:and\s+)?then\s+", text, flags=re.IGNORECASE)
        if 1 < len(parts) <= 5:
            plan = []
            for part in parts:
                actions, ctx = self._plan_actions(
                    normalized_input=part, raw_input=part, prior_ctx=ctx
                )
                plan.extend(actions)
            if all(a.action_type != "assistant_plan" for a in plan):
                return plan, ctx
            return [
                ActionProposal(
                    action_type="assistant_plan",
                    summary="Unsupported step",
                    raw_utterance=raw_input,
                )
            ], prior_ctx
        if len(parts) > 5:
            return [
                ActionProposal(
                    action_type="assistant_plan", summary="Too many steps", raw_utterance=raw_input
                )
            ], prior_ctx
        if lower in ("list events", "show events", "what's on my calendar", "show my calendar"):
            return [
                ActionProposal(
                    action_type="list_events",
                    summary="List temporary events",
                    raw_utterance=raw_input,
                )
            ], ctx
        if lower in ("delete it", "delete that note") and ctx.get("last_note"):
            text = "delete file " + ctx["last_note"]
        # 1. Catch explicit sensitive / blocked targets immediately in planning
        #    so PolicyEngine records them transparently.
        if any(
            kw in lower
            for kw in (
                "pay",
                "transfer",
                "bank",
                "venmo",
                "paypal",
                "wallet",
                "crypto",
                "coinbase",
                "metamask",
                "1password",
                "bitwarden",
                "lastpass",
                "authenticator",
                "authy",
                "disable firewall",
                "install apk",
            )
        ):
            return [
                ActionProposal(
                    action_type=self._infer_sensitive_verb(lower),
                    target_app=text,
                    summary=text,
                    raw_utterance=raw_input,
                )
            ], ctx

        # 2. Follow-up channel/body override on an active messaging context
        #    e.g., "use Slack instead" or "make the message say running 10 mins late"
        if ctx.get("last_intent") == "send_message" and (
            lower.startswith(("use ", "send it on ", "say "))
        ):
            recipient = ctx.get("last_recipient", "Contact")
            channel = ctx.get("last_channel", "WhatsApp")
            body = ctx.get("last_body", "Hello")
            if "slack" in lower:
                channel = "Slack"
            elif "telegram" in lower:
                channel = "Telegram"
            elif "whatsapp" in lower:
                channel = "WhatsApp"
            if lower.startswith("say "):
                body = text[4:].strip()
            ctx.update({"last_recipient": recipient, "last_channel": channel, "last_body": body})
            return [
                ActionProposal(
                    action_type="send_message",
                    target_app=channel,
                    recipient=recipient,
                    summary=f'"{body}" via {channel}',
                    raw_utterance=raw_input,
                    parameters={"body": body},
                )
            ], ctx

        # 3. Messaging intent: "Send a message to John on Slack saying Hey..."
        msg_match = re.match(
            r"(?:send\s+(?:a\s+)?message\s+to|message|text)\s+([A-Za-z][A-Za-z0-9_ ]*?)"
            r"(?:\s+on\s+(WhatsApp|Telegram|Slack))?"
            r"(?:\s+(?:saying|that|:)\s+(.+))?$",
            text,
            flags=re.IGNORECASE,
        )
        if msg_match:
            recipient = msg_match.group(1).strip()
            contact = self.memory.find_contact(recipient)
            channel = msg_match.group(2) or (
                contact.preferred_channel.title() if contact else "WhatsApp"
            )
            body = (msg_match.group(3) or "Hi!").strip()
            ctx.update(
                {
                    "last_intent": "send_message",
                    "last_recipient": recipient,
                    "last_channel": channel,
                    "last_body": body,
                }
            )
            return [
                ActionProposal(
                    action_type="send_message",
                    target_app=channel,
                    recipient=recipient,
                    summary=f'"{body}" via {channel}',
                    raw_utterance=raw_input,
                    parameters={"body": body},
                )
            ], ctx

        # 4. Calendar intent: "Schedule Design Review tomorrow at 10am" / "Create event..."
        cal_match = re.match(
            r"(?:schedule|create(?:\s+calendar)?\s+event|book)\s+(.+?)(?:\s+(?:at|on|for)\s+(.+))?$",
            text,
            flags=re.IGNORECASE,
        )
        if cal_match:
            title = cal_match.group(1).strip()
            when = (cal_match.group(2) or "unspecified").strip()
            is_shared = "team" in lower or "with " in lower
            ctx.update({"last_intent": "create_event", "last_event_title": title})
            return [
                ActionProposal(
                    action_type="create_event",
                    target_app="Calendar",
                    summary=f"Create calendar event '{title}' for {when}",
                    raw_utterance=raw_input,
                    is_shared_or_external=is_shared,
                    parameters={"title": title, "when": when},
                )
            ], ctx

        # 5. File deletion intent (confirmation gated + soft delete)
        del_match = re.fullmatch(r"(?:delete|remove)\s+file\s+([^\s]+)", text, flags=re.IGNORECASE)
        if del_match:
            rel_path = del_match.group(1).strip()
            return [
                ActionProposal(
                    action_type="delete_file",
                    target_app="Files",
                    target_path=rel_path,
                    summary=f"Move '{rel_path}' to sandbox trash",
                    raw_utterance=raw_input,
                    parameters={"path": rel_path},
                )
            ], ctx

        # 6. File organization / note intent
        if "organize" in lower and "file" in lower:
            return [
                ActionProposal(
                    action_type="organize_files",
                    target_app="Files",
                    summary="Organize workspace files into categorized folders",
                    raw_utterance=raw_input,
                    parameters={"moves": []},
                )
            ], ctx

        note_match = re.match(r"(?:create|save|write)\s+note\s+(.+)", text, flags=re.IGNORECASE)
        if note_match:
            content = note_match.group(1).strip()
            ctx["last_note"] = f"notes/{uuid.uuid4().hex}.md"
            return [
                ActionProposal(
                    action_type="create_note",
                    target_app="Notes",
                    target_path=ctx["last_note"],
                    summary="Save note to sandbox workspace",
                    raw_utterance=raw_input,
                    parameters={"path": ctx["last_note"], "content": content},
                )
            ], ctx

        # 7. Browser research intent
        url_match = re.search(r"(https?://\S+)", text)
        if url_match:
            url = url_match.group(1) if url_match else "https://docs.python.org/3/"
            return [
                ActionProposal(
                    action_type="browse_research",
                    target_app="Browser",
                    target_domain=url,
                    summary=f"Research {url}",
                    raw_utterance=raw_input,
                    parameters={"url": url},
                )
            ], ctx

        # 8. Open app intent
        open_match = re.search(r"^open\s+(.+)$", text, flags=re.IGNORECASE)
        if open_match:
            app_name = open_match.group(1).strip()
            return [
                ActionProposal(
                    action_type="open_app",
                    target_app=app_name,
                    summary=f"Open {app_name}",
                    raw_utterance=raw_input,
                )
            ], ctx

        # Fallback safe note/summary planning
        return [
            ActionProposal(
                action_type="assistant_plan",
                target_app="Vayu",
                summary=text,
                raw_utterance=raw_input,
            )
        ], ctx

    @staticmethod
    def _infer_sensitive_verb(lower_text: str) -> str:
        if any(w in lower_text for w in ("pay", "transfer", "bank", "venmo", "paypal", "crypto")):
            return "send_payment"
        if "install" in lower_text:
            return "install_software"
        if "firewall" in lower_text:
            return "disable_firewall"
        return "open_app"
