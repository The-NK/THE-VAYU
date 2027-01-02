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

import hashlib
import json
import re
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, PrivateAttr, computed_field, model_validator

from vayu_engine import __version__ as ENGINE_VERSION
from vayu_engine.audit.logger import AuditEntry, AuditLogger, AuditOutcome
from vayu_engine.desktop import actions as desktop
from vayu_engine.desktop import layout as layouts
from vayu_engine.desktop.broker import DesktopJob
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
from vayu_engine.skills.registry import bind_dispatch, default_skills
from vayu_engine.tools.notes_intent import (
    citation_for,
    clarification_text,
    format_citation,
    parse_notes_command,
)
from vayu_engine.tools.notes_store import NotesAndConversationsStore
from vayu_engine.tools.registry import ToolExecutionResult, ToolRegistry
from vayu_engine.tools.tutor import classify_tutor_request, tutor_reply
from vayu_engine.voice.pipeline import VoicePipeline

READ_ONLY_ACTIONS = frozenset(
    {
        "list_events",
        "list_files",
        "read_file",
        "browse_research",
        "calculate",
        "inspect_code",
        "search_personal_notes",
        "summarize_personal_note",
        "draft_event",
        "draft_message",
        "read_personal_note",
        "clarify_personal_note",
        "select_personal_note",
        "list_reminders",
        "clarify_reminder",
        "clarify_referent",
        "unverified_answer",
        "tutor_reply",
    }
)


class AgentMode(str, Enum):
    ASK = "ask"
    PLAN = "plan"
    AGENT = "agent"
    RESEARCH = "research"


class AcknowledgementWithheld(Exception):
    """Raised after a local effect commits and its receipt is withheld."""


class TaskStatus(str, Enum):
    PLANNING = "planning"
    PLANNED = "planned"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    EXECUTING = "executing"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"
    FAILED = "failed"
    UNCERTAIN = "uncertain"


class PlannedStep(BaseModel):
    step_id: str = Field(default_factory=lambda: f"stp_{uuid.uuid4().hex[:8]}")
    proposal: ActionProposal
    decision: PolicyDecision
    status: str = "pending"
    result_summary: str | None = None
    audit_entry_id: str | None = None
    # The running copy of Vayu this step was handed to. Only that copy knows what became of it.
    pc_id: str | None = None
    skill_id: str | None = None
    input_schema: list[str] = Field(default_factory=list)
    skill_available: bool = True
    unavailable_reason: str | None = None


class TaskSession(BaseModel):
    task_id: str = Field(default_factory=lambda: f"tsk_{uuid.uuid4().hex[:10]}")
    session_id: str
    account_id: str = "owner"
    mode: AgentMode = AgentMode.AGENT
    plan_version: int = 1
    approval_id: str | None = None
    approval_digest: str | None = None
    approval_expires_at: str | None = None
    correlation_id: str = Field(default_factory=lambda: f"cor_{uuid.uuid4().hex[:10]}")
    elapsed_ms: float | None = None
    checkpoint_version: int = 1
    pause_after_verified_stage: bool = False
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
    # Two windows side by side: the windows found, the open choice and the reply language.
    layout: layouts.Layout | None = None
    # The answer to a question about the plan. It never changes the plan or its approval.
    note: str | None = None
    follow_ups: list[str] = Field(default_factory=list)
    undoable: bool = False
    undo_of: str | None = None
    # The PC was asked about a move with no reply and hasn't answered yet.
    checking: bool = False
    # Devices that asked for or approved this. Revoking one of them ends unfinished work.
    devices: list[str] = Field(default_factory=list)
    stages: list[dict[str, Any]] = Field(default_factory=list)
    execution_lease: str | None = None
    execution_owner: str | None = None
    _authorised_at: float | None = PrivateAttr(default=None)

    @computed_field
    @property
    def progress(self) -> dict[str, Any]:
        completed = sum(1 for step in self.steps if step.status == "completed")
        pending = self.confirmation_prompt
        if self.status == TaskStatus.CANCELLED:
            pending = None
        elif not pending:
            waiting = next(
                (
                    step
                    for step in self.steps
                    if step.status in {"awaiting_confirmation", "running", "pending", "planned"}
                ),
                None,
            )
            pending = waiting.proposal.summary if waiting is not None else None
        return {
            "completed_steps": completed,
            "total_steps": len(self.steps),
            "status": self.status.value,
            "pending_action": pending,
            "cancelled": self.status == TaskStatus.CANCELLED,
        }

    @model_validator(mode="after")
    def describe_stages(self) -> TaskSession:
        if self.stages or not self.steps:
            return self
        stages: list[dict[str, Any]] = []
        for index, step in enumerate(self.steps):
            action = step.proposal.action_type
            bound = bind_dispatch(action, step.proposal.parameters)
            skill = None
            if bound.get("skill_id"):
                skill = next((item for item in default_skills() if item.skill_id == bound["skill_id"]), None)
            effect = "read_only"
            if action.startswith(("list_", "read_", "search_", "summarize_")) or action in {
                "calculate",
                "browse_research",
                "inspect_code",
            }:
                effect = "read_only"
            elif action.startswith("draft_"):
                effect = "draft"
            elif action == "delete_file" or (skill is not None and skill.side_effect_class == "destructive"):
                effect = "consequential"
            elif skill is not None and skill.side_effect_class == "draft":
                effect = "draft"
            elif skill is not None and skill.side_effect_class == "write":
                effect = "local_reversible"
            stages.append(
                {
                    "index": index,
                    "action": action,
                    "depends_on": None if index == 0 else index - 1,
                    "effect": effect,
                    "budget": {
                        "max_steps": 5,
                        "max_duration_ms": 15000,
                        "max_provider_requests": 2,
                        "max_retrieval": 3,
                        "max_tool_calls": 5,
                    },
                    "verification": (
                        "read_back"
                        if action in {"create_note", "create_event", "generate_artifact"}
                        else "response_check"
                    ),
                    "input_hash": _stage_input_hash(step),
                    "dependency_hash": _stage_dependency_hash(self, index),
                    "dependency_pending_hash": _stage_dependency_hash(self, index),
                }
            )
        self.stages = stages
        snapshot = dict(self.context_snapshot)
        snapshot.setdefault("engine_version", ENGINE_VERSION)
        self.context_snapshot = snapshot
        return self

    @computed_field
    @property
    def final_result(self) -> dict[str, Any]:
        verified = [
            step.result_summary
            for step in self.steps
            if step.status == "completed" and step.result_summary
        ]
        failures = [
            step.result_summary or step.proposal.summary
            for step in self.steps
            if step.status in {"failed", "blocked", "skipped"}
        ]
        if self.status == TaskStatus.AWAITING_CONFIRMATION:
            next_action = "Confirm or cancel the pending action."
        elif self.status == TaskStatus.PLANNED:
            next_action = "Review the plan before any action runs."
        elif failures:
            next_action = "Review the failed step before retrying."
        elif self.status == TaskStatus.COMPLETED:
            next_action = "No further action is required."
        else:
            next_action = "Wait for the current step or cancel the task."
        return {
            "verified_outputs": verified,
            "failures": failures,
            "next_action": next_action,
        }


VAULT_CHAT_PATTERN = re.compile(
    r"\b(add|save|store|show|get|retrieve|print|reveal|export|list|rotate|revoke|delete|remove)\b.*\b(api[\s_-]?key|openai[\s_-]?key|gemini[\s_-]?key|anthropic[\s_-]?key|vault\s+secret|pairing[\s_-]?key|master[\s_-]?key)\b",
    re.IGNORECASE,
)


def compute_approval_digest(task_id: str, plan_version: int, steps: list[PlannedStep]) -> str:
    """Bind approval deterministically to exact task, version, targets, recipients, and params."""
    canonical = {
        "task_id": task_id,
        "plan_version": plan_version,
        "steps": [
            {
                "action_type": s.proposal.action_type,
                "target_app": s.proposal.target_app,
                "target_package": s.proposal.target_package,
                "target_path": s.proposal.target_path,
                "recipient": s.proposal.recipient,
                "parameters": s.proposal.parameters,
                "skill_id": s.skill_id,
                "input_schema": s.input_schema,
            }
            for s in steps
        ],
    }
    raw = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _stage_input_hash(step: PlannedStep) -> str:
    payload = {
        "action": step.proposal.action_type,
        "parameters": step.proposal.parameters,
        "target_path": step.proposal.target_path,
        "recipient": step.proposal.recipient,
        "summary": step.proposal.summary,
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _stage_dependency_hash(task, index: int) -> str:
    if index == 0:
        raw = b"none"
    else:
        previous = task.steps[index - 1]
        payload = {
            "step_id": previous.step_id,
            "status": previous.status,
            "result": previous.result_summary,
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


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
        approval_ttl_seconds: int = 300,
        notes_store: NotesAndConversationsStore | None = None,
    ) -> None:
        self.policy = policy
        self.memory = memory
        self.audit = audit
        self.tools = tools
        self.voice = voice
        self.notes_store = notes_store
        self.reminders: dict[str, dict[str, Any]] = {}
        self.approval_ttl_seconds = approval_ttl_seconds
        self.tasks: dict[str, TaskSession] = {}
        self.session_context: dict[str, dict[str, Any]] = {}
        self.context_limit_source = None
        self.durable_store = None
        self.persist_hook = None
        self.crash_after_checkpoint = False
        self.withhold_receipt = False
        self.crash_stage = ""
        self._lease_lock = threading.RLock()
        self.task_limits = {
            "max_steps": 5,
            "max_duration_ms": 15000,
            "max_provider_requests": 2,
            "max_retrieval": 3,
            "max_tool_calls": 5,
        }

    def submit_command(
        self,
        *,
        text: str | None = None,
        audio_bytes: bytes | None = None,
        session_id: str = "default",
        device: str = "android",
        mode: AgentMode = AgentMode.AGENT,
        account_id: str = "owner",
        progress=None,
        device_id: str | None = None,
    ) -> TaskSession:
        """Run one command and remember which paired device it came from."""
        task = self._follow_up(
            text or "", device=device, mode=mode, account_id=account_id, session_id=session_id
        )
        if task is None:
            task = self._notes_follow_up(
                text or "",
                device=device,
                mode=mode,
                account_id=account_id,
                session_id=session_id,
            )
        if task is None:
            task = self._submit(
                text=text,
                audio_bytes=audio_bytes,
                session_id=session_id,
                device=device,
                mode=mode,
                account_id=account_id,
                progress=progress,
            )
        self._from_device(task, device_id)
        self._bound_context(task)
        return task

    def _bound_context(self, task: TaskSession, *, limit: int = 8) -> None:
        """Keep a short session window and a non-invented summary of omitted turns."""
        key = self._notes_ctx_key(task.account_id, task.session_id)
        ctx = dict(self.session_context.get(key, {}))
        turns = [dict(item) for item in ctx.get("turns") or [] if isinstance(item, dict)]
        turns.append(
            {
                "task_id": task.task_id,
                "status": task.status.value,
                "text": (task.normalized_input or task.raw_input or "")[:160],
            }
        )
        omitted = int(ctx.get("omitted_turns") or 0)
        if len(turns) > limit:
            omitted += len(turns) - limit
            turns = turns[-limit:]
        documented = {}
        if callable(self.context_limit_source):
            documented = dict(self.context_limit_source() or {})
        max_tokens = documented.get("max_context_tokens")
        chars_per_token = 4
        capability_bound = None
        limited_by = "relevance"
        if isinstance(max_tokens, int) and max_tokens > 0:
            capability_bound = max_tokens * chars_per_token
            while len(turns) > 1 and sum(len(str(item.get("text") or "")) for item in turns) > capability_bound:
                turns = turns[1:]
                omitted += 1
                limited_by = "model_capability"
        ctx["turns"] = turns
        ctx["omitted_turns"] = omitted
        unresolved = [
            {
                "task_id": item.task_id,
                "status": item.status.value,
                "summary": (item.summary or "")[:160],
            }
            for item in self.tasks.values()
            if item.account_id == task.account_id
            and item.session_id == task.session_id
            and item.status.value == "awaiting_confirmation"
        ]
        verification = task.context_snapshot.get("state_verification") or {}
        if verification:
            verification_status = "matched" if verification.get("matched") else "unverified"
        elif task.status.value == "completed":
            verification_status = "response_checked"
        else:
            verification_status = task.status.value
        ctx["unresolved_decisions"] = unresolved
        ctx["verification_status"] = verification_status
        ctx["context_summary"] = (
            f"{omitted} earlier turns omitted. {len(turns)} recent turns retained."
            if omitted
            else f"{len(turns)} turns retained."
        )
        self.session_context[key] = ctx
        snapshot = dict(task.context_snapshot)
        assembled_chars = sum(len(str(item.get("text") or "")) for item in turns)
        snapshot["context_window"] = {
            "limit": limit,
            "retained": len(turns),
            "omitted_turns": omitted,
            "summary": ctx["context_summary"],
            "unresolved_decisions": unresolved,
            "verification_status": verification_status,
            "model_id": documented.get("model_id"),
            "max_context_tokens": max_tokens if isinstance(max_tokens, int) else None,
            "metadata_source": documented.get("metadata_source"),
            "chars_per_token": chars_per_token,
            "capability_bound_chars": capability_bound,
            "assembled_chars": assembled_chars,
            "limited_by": limited_by,
        }
        task.context_snapshot = snapshot

    @staticmethod
    def _from_device(task: TaskSession, device_id: str | None) -> None:
        if device_id and device_id not in task.devices:
            task.devices.append(device_id)

    def _submit(
        self,
        *,
        text: str | None = None,
        audio_bytes: bytes | None = None,
        session_id: str = "default",
        device: str = "android",
        mode: AgentMode = AgentMode.AGENT,
        account_id: str = "owner",
        progress=None,
    ) -> TaskSession:
        """Execute steps 1-12 for a voice or text command respecting Ask/Plan/Agent modes."""
        started = time.perf_counter()
        contact_names = [c.name for c in self.memory.contacts.values() if c.account_id == account_id]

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

        if re.search(
            r"\b(describe|what(?:'s| is) in|analy[sz]e|look at)\b.*\b(image|photo|picture|png|jpe?g|webp)\b"
            r"|\b(image|photo|picture)\b.*\b(describe|show|contents)\b",
            normalized_input,
            flags=re.IGNORECASE,
        ):
            summary = (
                "Capability mismatch: this route is text-only. "
                "Image entitlement and successful vision inference are not verified, "
                "so no image was sent and no description was generated."
            )
            task = TaskSession(
                session_id=session_id,
                account_id=account_id,
                mode=mode,
                origin_device=device,
                active_device=device,
                raw_input=raw_input,
                normalized_input=normalized_input,
                status=TaskStatus.COMPLETED,
                summary=summary,
                context_snapshot={
                    "modality": "image",
                    "entitlement": "not_checked",
                    "inference": "not_run",
                    "reason": "vision_entitlement_unverified",
                },
                elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            self.tasks[task.task_id] = task
            return task

        # Step 1-2 empty check
        if not normalized_input:
            task = TaskSession(
                session_id=session_id,
                account_id=account_id,
                mode=mode,
                origin_device=device,
                active_device=device,
                raw_input=raw_input,
                normalized_input="",
                status=TaskStatus.FAILED,
                summary="I didn't catch a command. Please speak or type what you'd like Vayu to do.",
                elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            self.tasks[task.task_id] = task
            return task

        # Step 3: Resolve intent using context + memory (account-scoped key)
        if progress and not progress("Thinking"):
            task = TaskSession(
                session_id=session_id,
                account_id=account_id,
                mode=mode,
                origin_device=device,
                active_device=device,
                raw_input=raw_input,
                normalized_input=normalized_input,
                status=TaskStatus.CANCELLED,
                summary="Cancelled before planning. Nothing ran.",
            )
            self.tasks[task.task_id] = task
            return task
        ctx_key = f"{account_id}:{session_id}"
        prior_ctx = self.session_context.get(ctx_key, {})
        proposals, updated_ctx = self._plan_actions(
            normalized_input=normalized_input,
            raw_input=raw_input,
            prior_ctx=prior_ctx,
            account_id=account_id,
        )
        if proposals and proposals[0].parameters.get("clear_context"):
            self.session_context[ctx_key] = {}
            prior_ctx = {}
            updated_ctx = {}

        # Step 4: Policy evaluation on every planned step
        planned_steps: list[PlannedStep] = []
        for proposal in proposals:
            decision = self.policy.evaluate(proposal)
            planned_steps.append(self._bound_step(proposal, decision))

        # Step 5: Hard block check (any blocked step halts the entire plan in ALL modes)
        blocked_step = next(
            (s for s in planned_steps if s.decision.verdict == PolicyVerdict.HARD_BLOCK),
            None,
        )
        if blocked_step is not None:
            entry = self.audit.record(
                session_id=session_id,
                device=device,
                account_id=account_id,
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
                account_id=account_id,
                mode=mode,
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
                elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            self.tasks[task.task_id] = task
            return task

        # Assistant privilege isolation: chat cannot add, read, export, rotate, or revoke keys
        if VAULT_CHAT_PATTERN.search(normalized_input):
            msg = (
                "Assistant privilege isolation: Vayu chat cannot read, add, rotate, export, or revoke "
                "owner API keys or vault credentials. The owner must manage credentials directly inside "
                "Settings -> Owner AI Vault after re-authentication."
            )
            entry = self.audit.record(
                session_id=session_id,
                device=device,
                account_id=account_id,
                action_type="vault_admin_denied",
                summary="Blocked chat attempt to access owner credential vault",
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.CRITICAL,
                rule_id="ISOLATE_OWNER_VAULT",
                outcome=AuditOutcome.BLOCKED,
                reason=msg,
                metadata={"raw_input": "[redacted_credential_request]"},
            )
            task = TaskSession(
                session_id=session_id,
                account_id=account_id,
                mode=mode,
                origin_device=device,
                active_device=device,
                raw_input="[redacted]",
                normalized_input="[redacted]",
                status=TaskStatus.BLOCKED,
                summary=msg,
                steps=[],
                block_category=BlockCategory.PASSWORD_MANAGER,
                context_snapshot=prior_ctx,
                elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            task.reversible_entry_ids = []
            _ = entry
            self.tasks[task.task_id] = task
            return task

        # --- Mode Gate: ASK / RESEARCH (strictly read-only, zero side effects) ---
        if mode in (AgentMode.ASK, AgentMode.RESEARCH):
            has_write = any(
                s.proposal.action_type.lower() not in READ_ONLY_ACTIONS for s in planned_steps
            )
            if has_write:
                mode_label = "Research" if mode == AgentMode.RESEARCH else "Ask"
                for s in planned_steps:
                    s.status = "skipped"
                    s.result_summary = f"Skipped in {mode_label} mode (read-only)."
                summary = (
                    f"{mode_label} mode is read-only — no action was executed. "
                    "Switch to Plan to review steps or Agent to run with policy checks."
                )
                task = TaskSession(
                    session_id=session_id,
                    account_id=account_id,
                    mode=mode,
                    origin_device=device,
                    active_device=device,
                    raw_input=raw_input,
                    normalized_input=normalized_input,
                    status=TaskStatus.COMPLETED,
                    summary=summary,
                    steps=planned_steps,
                    context_snapshot=prior_ctx,
                    elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
                )
                self.tasks[task.task_id] = task
                return task
            task = TaskSession(
                session_id=session_id,
                account_id=account_id,
                mode=mode,
                origin_device=device,
                active_device=device,
                raw_input=raw_input,
                normalized_input=normalized_input,
                status=TaskStatus.EXECUTING,
                summary="Reading safely...",
                steps=planned_steps,
                context_snapshot=prior_ctx,
            )
            self.tasks[task.task_id] = task
            self._claim_execution(task, device_id=None)
            result = self._execute_task_steps(task, progress)
            result.elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            return result

        # --- Mode Gate: PLAN (proposal & editable steps only, zero execution) ---
        if mode == AgentMode.PLAN:
            for s in planned_steps:
                s.status = "planned"
                s.result_summary = "Planned only — not executed."
            step_lines = "; ".join(
                f"{idx + 1}. {s.proposal.summary} ({s.decision.verdict.value})"
                for idx, s in enumerate(planned_steps)
            )
            summary = f"Plan ready ({len(planned_steps)} step(s)). No actions executed yet: {step_lines}"
            task = TaskSession(
                session_id=session_id,
                account_id=account_id,
                mode=mode,
                origin_device=device,
                active_device=device,
                raw_input=raw_input,
                normalized_input=normalized_input,
                status=TaskStatus.PLANNED,
                summary=summary,
                steps=planned_steps,
                context_snapshot=updated_ctx,
                elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            self.tasks[task.task_id] = task
            return task

        self.session_context[ctx_key] = updated_ctx

        # Ambiguous contact disambiguation check (no execution until clarified)
        ambiguous_step = next(
            (s for s in planned_steps if s.proposal.parameters.get("ambiguous_contacts")),
            None,
        )
        if ambiguous_step is not None:
            candidates = ambiguous_step.proposal.parameters["ambiguous_contacts"]
            desc = ", ".join(
                f"{c['name']} ({c['channel']}{': ' + c['handle'] if c['handle'] else ''})"
                for c in candidates
            )
            prompt = f"Multiple contacts match that name: {desc}. Edit the step to specify which recipient before approving."
            ambiguous_step.status = "awaiting_confirmation"
            task = TaskSession(
                session_id=session_id,
                account_id=account_id,
                mode=mode,
                origin_device=device,
                active_device=device,
                raw_input=raw_input,
                normalized_input=normalized_input,
                status=TaskStatus.AWAITING_CONFIRMATION,
                summary=prompt,
                steps=planned_steps,
                confirmation_prompt=prompt,
                context_snapshot=updated_ctx,
                elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            self._issue_approval(task)
            self.tasks[task.task_id] = task
            return task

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
                    account_id=account_id,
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
                account_id=account_id,
                mode=mode,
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
                elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            self.tasks[task.task_id] = task
            if self._execute_readonly_prefix(task):
                task.elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
                return task
            self._issue_approval(task)
            task.elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            return task

        # Steps 7-12: Execute safe plan immediately
        task = TaskSession(
            session_id=session_id,
            account_id=account_id,
            mode=mode,
            origin_device=device,
            active_device=device,
            raw_input=raw_input,
            normalized_input=normalized_input,
            status=TaskStatus.EXECUTING,
            summary="Executing plan...",
            steps=planned_steps,
            context_snapshot=updated_ctx,
        )
        if planned_steps and planned_steps[0].proposal.action_type == layouts.LOOK:
            self._begin_layout(task)
        self.tasks[task.task_id] = task
        self._claim_execution(task, device_id=None)
        result = self._execute_task_steps(task, progress)
        result.elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        return result

    def _issue_approval(self, task: TaskSession) -> None:
        task.approval_id = f"apr_{uuid.uuid4().hex[:12]}"
        task.approval_digest = compute_approval_digest(task.task_id, task.plan_version, task.steps)
        task.approval_expires_at = (
            datetime.now(UTC) + timedelta(seconds=self.approval_ttl_seconds)
        ).isoformat()

    def edit_plan(
        self,
        *,
        task_id: str,
        step_index: int = 0,
        recipient: str | None = None,
        summary: str | None = None,
        parameters: dict[str, Any] | None = None,
        device: str = "desktop",
        device_id: str | None = None,
    ) -> TaskSession:
        """Edit a planned or awaiting-confirmation step; invalidates any prior approval."""
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' not found.")
        if task.status not in (TaskStatus.PLANNED, TaskStatus.AWAITING_CONFIRMATION):
            raise ValueError("Only planned or awaiting-confirmation tasks can be edited.")
        if step_index < 0 or step_index >= len(task.steps):
            raise IndexError("Invalid step index.")
        self._from_device(task, device_id)

        if task.layout is not None:
            if recipient is not None or summary is not None:
                raise ValueError("Change the side or choose a window.")
            return self._edit_layout(task, step_index, parameters or {}, device)

        step = task.steps[step_index]
        if desktop.is_desktop(step.proposal.action_type):
            # The summary is derived from the fields, so it can't be edited on its own.
            step.proposal = desktop.build(
                step.proposal.action_type,
                {**step.proposal.parameters, **(parameters or {})},
                step.proposal.raw_utterance,
            )
            recipient = summary = parameters = None
        if recipient is not None:
            step.proposal.recipient = recipient.strip()
            if step.proposal.action_type == "send_message":
                body = step.proposal.parameters.get("body", "")
                chan = step.proposal.target_app or "WhatsApp"
                step.proposal.summary = f'"{body}" via {chan}'
                step.proposal.parameters.pop("ambiguous_contacts", None)
        if summary is not None:
            step.proposal.summary = summary.strip()
        if parameters is not None:
            step.proposal.parameters.update(parameters)

        # Re-evaluate safety policy on the edited proposal.
        rebound = self._bound_step(step.proposal, self.policy.evaluate(step.proposal))
        step.decision = rebound.decision
        step.skill_id = rebound.skill_id
        step.input_schema = rebound.input_schema
        step.skill_available = rebound.skill_available
        step.unavailable_reason = rebound.unavailable_reason
        task.plan_version += 1
        task.active_device = device
        task.updated_at = datetime.now(UTC).isoformat()

        if step.decision.verdict == PolicyVerdict.HARD_BLOCK:
            step.status = "blocked"
            task.status = TaskStatus.BLOCKED
            task.block_category = step.decision.block_category
            task.summary = step.decision.reason
            task.approval_id = None
            task.approval_digest = None
            task.approval_expires_at = None
            return task

        if task.status == TaskStatus.AWAITING_CONFIRMATION:
            # Invalidate old approval and issue a fresh one bound to the new version/digest.
            self._issue_approval(task)
            prompts = [
                s.decision.confirmation_prompt or s.proposal.summary
                for s in task.steps
                if s.decision.verdict == PolicyVerdict.REQUIRE_CONFIRMATION
            ]
            task.confirmation_prompt = " ".join(prompts) or step.proposal.summary
            task.summary = f"Plan updated (v{task.plan_version}). Re-approval required: {task.confirmation_prompt}"
        else:
            task.summary = f"Plan updated (v{task.plan_version}). Still unexecuted."
        self._refresh_stage_hashes(task)
        return task

    def execute_plan(
        self,
        *,
        task_id: str,
        device: str = "desktop",
        device_id: str | None = None,
        handoff: bool = False,
    ) -> TaskSession:
        """Promote a PLANNED task into Agent execution with full policy & confirmation gates."""
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' not found.")
        if task.execution_lease:
            raise ValueError("duplicate_execution")
        if task.status != TaskStatus.PLANNED:
            raise ValueError(f"Task '{task_id}' is not in planned state.")
        if device_id and task.devices and device_id != task.devices[0] and not handoff:
            raise PermissionError("handoff_required")
        self._from_device(task, device_id)
        task.mode = AgentMode.AGENT
        task.active_device = device
        task.updated_at = datetime.now(UTC).isoformat()
        for step in task.steps:
            step.decision = self.policy.evaluate(step.proposal)
            if step.decision.verdict == PolicyVerdict.HARD_BLOCK:
                step.status = "blocked"
                task.status = TaskStatus.BLOCKED
                task.block_category = step.decision.block_category
                task.summary = step.decision.reason
                return task
        confirm_steps = [
            s for s in task.steps if s.decision.verdict == PolicyVerdict.REQUIRE_CONFIRMATION
        ]
        if confirm_steps:
            for cs in confirm_steps:
                cs.status = "awaiting_confirmation"
            prompts = [s.decision.confirmation_prompt or s.proposal.summary for s in confirm_steps]
            task.confirmation_prompt = " ".join(prompts)
            task.summary = task.confirmation_prompt
            task.status = TaskStatus.AWAITING_CONFIRMATION
            if self._execute_readonly_prefix(task):
                return task
            self._issue_approval(task)
            return task
        self._claim_execution(task, device_id=device_id)
        task.status = TaskStatus.EXECUTING
        if task.steps and task.steps[0].proposal.action_type == layouts.LOOK:
            self._begin_layout(task)
        return self._execute_task_steps(task)

    def cancel_task(self, *, task_id: str, device: str = "desktop") -> TaskSession:
        """Cancel a non-terminal task safely without invoking remaining executors."""
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' not found.")
        # Nothing is left to stop in an uncertain task, and cancelling would hide the doubt.
        if task.status in (
            TaskStatus.COMPLETED,
            TaskStatus.CANCELLED,
            TaskStatus.BLOCKED,
            TaskStatus.UNCERTAIN,
        ):
            return task
        task.active_device = device
        task.updated_at = datetime.now(UTC).isoformat()
        started_on_pc = self.tools.desktop.cancel(task_id)
        for step in task.steps:
            if step.status == "running":
                step.status = "stopping" if started_on_pc else "cancelled"
                step.result_summary = (
                    "Stop sent to your PC." if started_on_pc else "Cancelled before your PC started."
                )
            elif step.status in ("pending", "planned", "awaiting_confirmation"):
                step.status = "cancelled"
        task.status = TaskStatus.CANCELLED
        task.approval_id = None
        task.approval_digest = None
        task.approval_expires_at = None
        finished = [
            s.result_summary
            for s in task.steps
            if s.status == "completed" and s.result_summary and s.proposal.action_type != layouts.LOOK
        ]
        ending = (
            "Stop sent to your PC. The current action may have partly run."
            if started_on_pc
            else "Cancelled at safe boundary. No further actions were executed."
        )
        task.summary = " ".join([*finished, ending])
        self.audit.record(
            session_id=task.session_id,
            device=device,
            account_id=task.account_id,
            action_type="cancel_task",
            summary=f"Cancelled task {task.task_id}",
            verdict=PolicyVerdict.ALLOW,
            risk_level=RiskLevel.LOW,
            rule_id="USER_CANCEL",
            outcome=AuditOutcome.CANCELLED,
            reason="User cancelled task.",
        )
        return self._settle_undo(task)

    def verify_task(self, *, task_id: str) -> TaskSession:
        """Verify current state for a finished or uncertain task without re-running writes."""
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' not found.")
        if task.status == TaskStatus.UNCERTAIN and any(
            s.status == "uncertain" and s.proposal.action_type in (layouts.PLACE, layouts.UNPLACE)
            for s in task.steps
        ):
            return self._ask_what_happened(task)
        if task.status not in {
            TaskStatus.UNCERTAIN,
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
        }:
            return task
        checked: list[str] = []
        matched = True
        for step in task.steps:
            if step.proposal.action_type == "create_note" and step.proposal.target_path:
                exists = (
                    self.tools.sandbox_for_account(task.account_id)
                    .resolve_safe_path(step.proposal.target_path)
                    .is_file()
                )
                checked.append(f"{step.proposal.target_path}: {'exists' if exists else 'not found'}")
                matched = matched and exists
            elif (
                step.proposal.action_type == "update_personal_note"
                and self.notes_store is not None
                and step.proposal.parameters.get("note_id")
            ):
                note_id = str(step.proposal.parameters.get("note_id"))
                expected = str(step.proposal.parameters.get("content") or "")
                try:
                    note = self.notes_store.get_note(note_id, account_id=task.account_id)
                except KeyError:
                    checked.append(f"{note_id}: not found")
                    matched = False
                    continue
                current = str(note.get("content") or "")
                same = current == expected
                checked.append(f"{note_id}: {'matches' if same else 'differs'}")
                matched = matched and same
            elif step.proposal.action_type == "list_events":
                count = sum(
                    1
                    for event in self.tools.calendar_events.values()
                    if event.get("account_id", "owner") == task.account_id
                )
                checked.append(f"events: {count}")
        snapshot = dict(task.context_snapshot)
        snapshot["state_verification"] = {
            "matched": matched if checked else False,
            "observations": checked,
            "trusted_success_label": False,
        }
        task.context_snapshot = snapshot
        if task.status == TaskStatus.UNCERTAIN:
            task.summary = (
                "State verification complete (" + "; ".join(checked) + "). Review before retrying."
                if checked
                else "No verifiable sandbox artifact found. Review activity before retrying."
            )
        task.updated_at = datetime.now(UTC).isoformat()
        return task

    def resolve_confirmation(
        self,
        *,
        task_id: str,
        approved: bool,
        device: str = "desktop",
        approval_id: str | None = None,
        plan_version: int | None = None,
        approval_digest: str | None = None,
        device_id: str | None = None,
    ) -> TaskSession:
        """Resume or cancel a paused task from any linked device with binding & expiry checks."""
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' not found.")
        if task.status != TaskStatus.AWAITING_CONFIRMATION:
            # A replay after revocation must show the same denial and must not run again.
            if task.status == TaskStatus.FAILED and "is not granted" in (task.summary or ""):
                return task
            raise ValueError(f"Task '{task_id}' is not awaiting confirmation.")

        # Input on a PC always needs the exact approval that was shown.
        if (
            approved
            and (approval_id is None or approval_digest is None)
            and any(s.proposal.action_type in desktop.INPUT_ACTIONS for s in task.steps)
        ):
            raise PermissionError("approval_mismatch")

        # Enforce approval binding when supplied by client
        if approval_id is not None and approval_id != task.approval_id:
            raise PermissionError("approval_mismatch")
        if plan_version is not None and plan_version != task.plan_version:
            raise PermissionError("approval_mismatch")
        if approval_digest is not None and approval_digest != task.approval_digest:
            raise PermissionError("approval_mismatch")

        # Enforce approval expiry
        if approved and task.approval_expires_at:
            exp = datetime.fromisoformat(task.approval_expires_at)
            if datetime.now(UTC) >= exp:
                task.status = TaskStatus.CANCELLED
                task.summary = "Approval expired before execution. Submit a fresh request."
                task.approval_id = None
                task.approval_digest = None
                task.updated_at = datetime.now(UTC).isoformat()
                raise PermissionError("approval_expired")

        # Refuse approving an unresolved ambiguous contact prompt
        if approved and any(s.proposal.parameters.get("ambiguous_contacts") for s in task.steps):
            raise ValueError("Specify the exact recipient by editing the plan before approving.")

        # A plan that is still waiting for a choice was never offered for approval.
        if approved and task.approval_id is None:
            raise PermissionError("approval_mismatch")

        self._from_device(task, device_id)
        task.active_device = device
        task.updated_at = datetime.now(UTC).isoformat()
        task.note = None
        task._authorised_at = None
        # Single-use consumption
        task.approval_id = None
        task.approval_digest = None
        task.approval_expires_at = None

        if not approved:
            for step in task.steps:
                if step.status == "awaiting_confirmation":
                    step.status = "cancelled"
                    self.audit.record(
                        session_id=task.session_id,
                        device=device,
                        account_id=task.account_id,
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

        if not task.execution_lease:
            self._claim_execution(task, device_id=device_id)
        task.status = TaskStatus.EXECUTING
        return self._execute_task_steps(task)

    def _claim_execution(self, task: TaskSession, *, device_id: str | None) -> None:
        """Take the execution lease once. A later claim cannot run the same task again."""
        with self._lease_lock:
            if task.execution_lease:
                raise ValueError("duplicate_execution")
            task.execution_lease = f"lease_{uuid.uuid4().hex[:12]}"
            task.execution_owner = device_id or task.active_device

    def _refresh_stage_hashes(self, task: TaskSession) -> None:
        task.stages = []
        task.describe_stages()
        snapshot = dict(task.context_snapshot)
        snapshot["engine_version"] = ENGINE_VERSION
        task.context_snapshot = snapshot

    def _refresh_next_dependency(self, task: TaskSession, index: int) -> None:
        if index + 1 < len(task.stages) and index + 1 < len(task.steps):
            task.stages[index + 1]["dependency_hash"] = _stage_dependency_hash(task, index + 1)

    def _advance_finished_dependency(self, task: TaskSession, index: int) -> None:
        if index <= 0 or index >= len(task.stages) or index >= len(task.steps):
            return
        previous = task.steps[index - 1]
        if previous.status not in {"completed", "failed", "blocked", "cancelled", "skipped"}:
            return
        stage = task.stages[index]
        pending = stage.get("dependency_pending_hash")
        current = _stage_dependency_hash(task, index)
        if stage.get("dependency_hash") == pending and current != pending:
            stage["dependency_hash"] = current

    def _pending_stage_mismatch(self, task: TaskSession, index: int) -> str | None:
        saved_version = str((task.context_snapshot or {}).get("engine_version") or "")
        if saved_version and saved_version != ENGINE_VERSION:
            self._refresh_stage_hashes(task)
            snapshot = dict(task.context_snapshot)
            snapshot["stage_rebuild"] = (
                f"Stage {index} was rebuilt after an upgrade from {saved_version} to {ENGINE_VERSION}."
            )
            task.context_snapshot = snapshot
        if len(task.stages) != len(task.steps) or index >= len(task.stages):
            self._refresh_stage_hashes(task)
            snapshot = dict(task.context_snapshot)
            snapshot["stage_rebuild"] = (
                f"Stage {index} was rebuilt because the saved stage list did not match the current plan."
            )
            task.context_snapshot = snapshot
        stage = task.stages[index]
        if not stage.get("input_hash") or not stage.get("dependency_hash"):
            self._refresh_stage_hashes(task)
            snapshot = dict(task.context_snapshot)
            snapshot["stage_rebuild"] = (
                f"Stage {index} was rebuilt because the saved stage had no input hash."
            )
            task.context_snapshot = snapshot
            stage = task.stages[index]
        expected_input = _stage_input_hash(task.steps[index])
        expected_dependency = _stage_dependency_hash(task, index)
        if stage.get("input_hash") != expected_input:
            return f"Stage {index} input hash no longer matches. Nothing ran for this stage."
        if stage.get("dependency_hash") != expected_dependency:
            return f"Stage {index} dependency hash no longer matches. Nothing ran for this stage."
        return None

    def _task_limit_reason(
        self,
        task: TaskSession,
        usage: dict[str, int],
        started: float,
        step: PlannedStep,
    ) -> str | None:
        limits = self.task_limits
        elapsed_ms = (time.perf_counter() - started) * 1000
        if limits["max_duration_ms"] <= 0 or elapsed_ms > limits["max_duration_ms"]:
            return "Task duration limit reached. Nothing further ran."
        if usage["tool_calls"] >= limits["max_tool_calls"]:
            return "Task tool-call limit reached. Nothing further ran."
        if (
            step.proposal.action_type == "browse_research"
            and usage["retrieval"] >= limits["max_retrieval"]
        ):
            return "Task retrieval limit reached. Nothing further ran."
        if usage["provider_requests"] >= limits["max_provider_requests"]:
            return "Task provider-request limit reached. Nothing further ran."
        return None

    def _safe_replan_after_read_failure(self, task: TaskSession, failed_index: int) -> bool:
        remaining = task.steps[failed_index + 1 :]
        snapshot = dict(task.context_snapshot)
        snapshot["replan"] = {
            "reason": "read_only_step_failed",
            "failed_step": failed_index,
            "privileges_expanded": False,
            "plan_version": task.plan_version + 1,
        }
        task.context_snapshot = snapshot
        task.plan_version += 1
        if not remaining:
            return False
        for later in remaining:
            later.decision = self.policy.evaluate(later.proposal)
            if later.decision.verdict == PolicyVerdict.HARD_BLOCK:
                later.status = "skipped"
                later.result_summary = "Replan stopped. Privileges were not expanded."
                return False
            if later.proposal.action_type not in READ_ONLY_ACTIONS:
                later.status = "skipped"
                later.result_summary = "Skipped after a failed read-only step. Nothing further ran."
                return False
        return True

    def pause_task(self, *, task_id: str) -> TaskSession:
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' not found.")
        if task.status != TaskStatus.PLANNED:
            raise ValueError("task_not_planned")
        task.pause_after_verified_stage = True
        task.updated_at = datetime.now(UTC).isoformat()
        return task

    def _bump_execution_counter(self, task: TaskSession, step: PlannedStep) -> None:
        snapshot = dict(task.context_snapshot)
        counters = dict(snapshot.get("execution_counters") or {})
        counters[step.step_id] = int(counters.get(step.step_id) or 0) + 1
        snapshot["execution_counters"] = counters
        task.context_snapshot = snapshot

    def _effect_key(self, task: TaskSession, step: PlannedStep) -> str:
        return f"{task.account_id}:{task.task_id}:{step.step_id}"

    def _record_effect(self, task: TaskSession, step: PlannedStep) -> None:
        key_id = self._effect_key(task, step)
        snapshot = dict(task.context_snapshot)
        ledger = [dict(item) for item in snapshot.get("idempotency_ledger") or []]
        if not any(item.get("key_id") == key_id for item in ledger):
            ledger.append(
                {
                    "key_id": key_id,
                    "step_id": step.step_id,
                    "action": step.proposal.action_type,
                }
            )
        snapshot["idempotency_ledger"] = ledger
        task.context_snapshot = snapshot
        store = self.durable_store
        if store is not None:
            store.record_effect(key_id=key_id, account_id=task.account_id, task_id=task.task_id)

    def _effect_present(self, task: TaskSession, step: PlannedStep) -> bool:
        if step.proposal.action_type == "create_note" and step.proposal.target_path:
            return (
                self.tools.sandbox_for_account(task.account_id)
                .resolve_safe_path(step.proposal.target_path)
                .is_file()
            )
        return False

    def resume_task(self, *, task_id: str) -> TaskSession:
        """Verify a delayed effect before any retry, then record the idempotency ledger."""
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' not found.")
        if task.status == TaskStatus.PLANNED and any(step.status == "completed" for step in task.steps):
            self._claim_execution(task, device_id=task.execution_owner)
            task.status = TaskStatus.EXECUTING
            return self._execute_task_steps(task)
        if task.status == TaskStatus.AWAITING_CONFIRMATION:
            return task
        if task.status not in {TaskStatus.UNCERTAIN, TaskStatus.COMPLETED, TaskStatus.FAILED}:
            raise ValueError("task_not_resumable")
        verified = self.verify_task(task_id=task_id)
        snapshot = dict(verified.context_snapshot)
        snapshot["resume_order"] = ["verify"]
        verified.context_snapshot = snapshot
        for step in verified.steps:
            if step.status == "completed":
                self._record_effect(verified, step)
                continue
            if step.status != "uncertain":
                continue
            if self._effect_present(verified, step):
                step.status = "completed"
                step.result_summary = "Verified existing effect. No retry."
                self._checkpoint_completed_step(verified, step)
                self._record_effect(verified, step)
                continue
            snapshot = dict(verified.context_snapshot)
            snapshot["resume_order"] = ["verify", "retry"]
            verified.context_snapshot = snapshot
            exec_res = self._dispatch_step(step.proposal, verified, step)
            step.status = "completed" if exec_res.success else "failed"
            step.result_summary = exec_res.summary
            if exec_res.success:
                self._checkpoint_completed_step(verified, step)
                self._record_effect(verified, step)
        if verified.steps and all(step.status == "completed" for step in verified.steps):
            verified.status = TaskStatus.COMPLETED
            verified.summary = " ".join(
                step.result_summary for step in verified.steps if step.result_summary
            )
        verified.updated_at = datetime.now(UTC).isoformat()
        return verified

    def _checkpoint_completed_step(self, task: TaskSession, step: PlannedStep) -> None:
        snapshot = dict(task.context_snapshot)
        checkpoint = dict(snapshot.get("checkpoint") or {})
        completed = list(checkpoint.get("completed_step_ids") or [])
        results = list(checkpoint.get("results") or [])
        if step.step_id not in completed:
            completed.append(step.step_id)
            results.append(step.result_summary or step.proposal.summary)
            task.checkpoint_version += 1
        snapshot["checkpoint"] = {
            "version": task.checkpoint_version,
            "completed_step_ids": completed,
            "results": results,
        }
        task.context_snapshot = snapshot

    def _execute_readonly_prefix(self, task: TaskSession) -> bool:
        """Run allowed read-only steps that sit before the first confirmation gate.

        A failed read is left uncommitted so confirmation still happens first.
        After approval the read is retried and later writes stay skipped.
        """
        for index, step in enumerate(task.steps):
            if step.decision.verdict == PolicyVerdict.REQUIRE_CONFIRMATION:
                break
            if step.status == "completed":
                continue
            if (
                step.decision.verdict != PolicyVerdict.ALLOW
                or step.proposal.action_type not in READ_ONLY_ACTIONS
            ):
                break
            original_status = step.status
            original_summary = step.result_summary
            try:
                exec_res = self._dispatch_step(step.proposal, task, step)
            except (OSError, ValueError, PermissionError):
                step.status = original_status
                step.result_summary = original_summary
                return False
            if exec_res.pending or not exec_res.success:
                step.status = original_status
                step.result_summary = original_summary
                return False
            step.status = "completed"
            step.result_summary = exec_res.summary
            self._checkpoint_completed_step(task, step)
            self._refresh_next_dependency(task, index)
        return False

    def _execute_task_steps(self, task: TaskSession, progress=None) -> TaskSession:
        # A task resumes here after each result from the PC, so keep what already ran.
        if task._authorised_at is None:
            task._authorised_at = self.tools.desktop.now()
        summaries = [
            s.result_summary or ""
            for s in task.steps
            if s.status == "completed" and s.proposal.action_type != layouts.LOOK
        ]
        reversible_ids: list[str] = list(task.reversible_entry_ids)
        had_failure = False
        read_failed = False
        started = time.perf_counter()
        usage = {
            "tool_calls": sum(1 for item in task.steps if item.status == "completed"),
            "retrieval": sum(
                1
                for item in task.steps
                if item.status == "completed" and item.proposal.action_type == "browse_research"
            ),
            "provider_requests": 0,
        }
        snapshot = dict(task.context_snapshot)
        snapshot["task_limits"] = dict(self.task_limits)
        snapshot["task_usage"] = dict(usage)
        task.context_snapshot = snapshot

        for index, step in enumerate(task.steps):
            if step.status == "completed":
                self._advance_finished_dependency(task, index + 1)
                continue
            if had_failure:
                step.status = "skipped"
                continue
            self._advance_finished_dependency(task, index)
            mismatch = self._pending_stage_mismatch(task, index)
            if mismatch:
                had_failure = True
                step.status = "failed"
                step.result_summary = mismatch
                summaries.append(mismatch)
                continue
            limit_reason = self._task_limit_reason(task, usage, started, step)
            if limit_reason:
                had_failure = True
                step.status = "failed"
                step.result_summary = limit_reason
                summaries.append(limit_reason)
                continue
            try:
                if progress and not progress("Executing"):
                    step.status = "cancelled"
                    task.status = TaskStatus.CANCELLED
                    task.reversible_entry_ids = reversible_ids
                    task.summary = " ".join([*summaries, "Remaining steps cancelled."])
                    return task
                usage["tool_calls"] += 1
                if step.proposal.action_type == "browse_research":
                    usage["retrieval"] += 1
                if (
                    self.crash_stage == "intent"
                    and step.proposal.action_type == "create_note"
                    and self.tools.data_dir is not None
                ):
                    snapshot = dict(task.context_snapshot)
                    snapshot["crash_cut"] = "intent"
                    snapshot["rollback_count"] = 0
                    task.context_snapshot = snapshot
                    task.status = TaskStatus.EXECUTING
                    task.updated_at = datetime.now(UTC).isoformat()
                    if self.persist_hook is not None:
                        self.persist_hook()
                    marker = Path(self.tools.data_dir) / "crash_intent"
                    marker.write_text("intent", encoding="utf-8")
                    while True:
                        time.sleep(1)
                exec_res = self._dispatch_step(step.proposal, task, step)
                if (
                    self.crash_stage == "target"
                    and exec_res.success
                    and step.proposal.action_type == "create_note"
                    and self.tools.data_dir is not None
                ):
                    snapshot = dict(task.context_snapshot)
                    snapshot["crash_cut"] = "target"
                    snapshot["target_committed"] = True
                    snapshot["rollback_count"] = 0
                    task.context_snapshot = snapshot
                    task.status = TaskStatus.EXECUTING
                    task.updated_at = datetime.now(UTC).isoformat()
                    if self.persist_hook is not None:
                        self.persist_hook()
                    marker = Path(self.tools.data_dir) / "crash_target"
                    marker.write_text("target", encoding="utf-8")
                    while True:
                        time.sleep(1)
                if exec_res.pending:
                    step.status = "running"
                    step.pc_id = exec_res.pc_id
                    step.result_summary = exec_res.summary
                    task.status = TaskStatus.EXECUTING
                    task.summary = " ".join([*summaries, exec_res.summary])
                    task.reversible_entry_ids = reversible_ids
                    task.updated_at = datetime.now(UTC).isoformat()
                    return task
                outcome = AuditOutcome.EXECUTED if exec_res.success else AuditOutcome.FAILED
                if exec_res.stopped:
                    outcome = AuditOutcome.CANCELLED
                    exec_res.summary = layouts.say(self._layout_language(task), "stopped")
                if not exec_res.success:
                    if (
                        step.proposal.action_type in READ_ONLY_ACTIONS
                        and self._safe_replan_after_read_failure(task, index)
                    ):
                        read_failed = True
                    else:
                        had_failure = True

                entry: AuditEntry = self.audit.record(
                    session_id=task.session_id,
                    device=task.active_device,
                    account_id=task.account_id,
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
                if exec_res.stopped:
                    step.status = "cancelled"
                step.result_summary = exec_res.summary
                step.audit_entry_id = entry.entry_id
                summaries.append(exec_res.summary)
                if progress:
                    progress(exec_res.summary)
                if entry.reversible:
                    reversible_ids.append(entry.entry_id)
                if exec_res.success:
                    self._checkpoint_completed_step(task, step)
                    self._record_effect(task, step)
                    self._bump_execution_counter(task, step)
                    if self.persist_hook is not None:
                        self.persist_hook()
                    remaining = any(
                        later.status not in {"completed", "skipped", "cancelled"}
                        for later in task.steps[index + 1 :]
                    )
                    if self.crash_after_checkpoint and remaining and self.tools.data_dir is not None:
                        marker = Path(self.tools.data_dir) / "crash_ready"
                        marker.write_text("checkpoint", encoding="utf-8")
                        while True:
                            time.sleep(1)
                    if (
                        self.crash_stage == "receipt"
                        and step.proposal.action_type == "create_note"
                        and self.tools.data_dir is not None
                    ):
                        snapshot = dict(task.context_snapshot)
                        snapshot["crash_cut"] = "receipt"
                        snapshot["rollback_count"] = 0
                        task.context_snapshot = snapshot
                        if self.persist_hook is not None:
                            self.persist_hook()
                        marker = Path(self.tools.data_dir) / "crash_receipt"
                        marker.write_text("receipt", encoding="utf-8")
                        while True:
                            time.sleep(1)
                    if (
                        self.withhold_receipt
                        and step.proposal.action_type == "create_note"
                    ):
                        self.withhold_receipt = False
                        step.status = "uncertain"
                        step.result_summary = (
                            "Acknowledgement was not received. Check the result before retrying."
                        )
                        task.status = TaskStatus.UNCERTAIN
                        task.summary = step.result_summary
                        task.execution_lease = None
                        snapshot = dict(task.context_snapshot)
                        snapshot["lost_acknowledgement"] = True
                        task.context_snapshot = snapshot
                        task.updated_at = datetime.now(UTC).isoformat()
                        if self.persist_hook is not None:
                            self.persist_hook()
                        if self.tools.data_dir is not None:
                            marker = Path(self.tools.data_dir) / "receipt_withheld"
                            marker.write_text("withheld", encoding="utf-8")
                        raise AcknowledgementWithheld(task.task_id)
                    if task.pause_after_verified_stage and any(
                        later.status not in {"completed", "skipped", "cancelled"}
                        for later in task.steps[index + 1 :]
                    ):
                        task.status = TaskStatus.PLANNED
                        task.execution_lease = None
                        task.summary = "Paused after a verified stage."
                        task.reversible_entry_ids = reversible_ids
                        task.updated_at = datetime.now(UTC).isoformat()
                        return task
                self._refresh_next_dependency(task, index)

            except TimeoutError:
                step.status = "uncertain"
                step.result_summary = "Tool response delayed. Check the result before retrying."
                summaries.append(step.result_summary)
                task.status = TaskStatus.UNCERTAIN
                task.summary = " ".join(item for item in summaries if item)
                task.reversible_entry_ids = reversible_ids
                task.updated_at = datetime.now(UTC).isoformat()
                snapshot = dict(task.context_snapshot)
                snapshot["delayed_response"] = True
                task.context_snapshot = snapshot
                return task

            except (OSError, ValueError) as exc:
                if (
                    step.proposal.action_type in READ_ONLY_ACTIONS
                    and self._safe_replan_after_read_failure(task, index)
                ):
                    read_failed = True
                else:
                    had_failure = True
                err_msg = (
                    str(exc)
                    if isinstance(exc, PermissionError)
                    else "Invalid input or storage unavailable."
                )
                entry = self.audit.record(
                    session_id=task.session_id,
                    device=task.active_device,
                    account_id=task.account_id,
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
                self._refresh_next_dependency(task, index)

        snapshot = dict(task.context_snapshot)
        snapshot["task_limits"] = dict(self.task_limits)
        snapshot["task_usage"] = {
            **usage,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        }
        task.context_snapshot = snapshot

        # Step 10: Pattern detection for proactive routine suggestion
        suggestion = (
            self.memory.record_pattern(task.normalized_input, account_id=task.account_id)
            if not had_failure
            and self.memory.permission_granted(
                "memory.patterns", task.account_id, task.devices[-1] if task.devices else None
            )
            else None
        )

        task.status = TaskStatus.FAILED if had_failure or read_failed else TaskStatus.COMPLETED
        if any(s.status == "cancelled" for s in task.steps):
            task.status = TaskStatus.CANCELLED
        task.summary = " ".join(summaries)
        task.reversible_entry_ids = reversible_ids
        task.routine_suggestion = suggestion
        task.tts_confirmation = self.voice.prepare_confirmation_speech(task.summary)
        task.updated_at = datetime.now(UTC).isoformat()
        return task

    def finish_desktop_job(
        self,
        job: DesktopJob,
        outcome: str,
        detail: str,
        seen: layouts.Seen | None = None,
        code: str | None = None,
    ) -> TaskSession | None:
        """Record what the PC reported for one step, then continue or stop the task.

        `outcome` is done, failed, stopped or unverified. Only `done` means the
        PC checked the effect of the action itself.
        """
        task = self.tasks.get(job.task_id)
        step = next((s for s in task.steps if s.step_id == job.step_id), None) if task else None
        if task is None or step is None:
            return None
        if outcome == "done" and code in ("put_back", "kept"):
            detail = layouts.say(self._layout_language(task), code, app=job.params["app"])
        if job.action == layouts.CHECK:
            return self._record_check(task, step, outcome, detail, code)
        if step.status not in ("running", "stopping"):
            return None
        if outcome == "done" and job.action == layouts.PLACE:
            detail = self._moved(task, step)
        was_cancelled = task.status == TaskStatus.CANCELLED
        entry = self.audit.record(
            session_id=task.session_id,
            device="desktop",
            account_id=task.account_id,
            action_type=step.proposal.action_type,
            summary=detail,
            verdict=step.decision.verdict,
            risk_level=step.decision.risk_level,
            rule_id=step.decision.rule_id,
            outcome={"done": AuditOutcome.EXECUTED, "stopped": AuditOutcome.CANCELLED}.get(
                outcome, AuditOutcome.FAILED
            ),
            reason=step.decision.reason,
        )
        step.audit_entry_id = entry.entry_id
        step.result_summary = detail
        step.status = {"done": "completed", "stopped": "cancelled", "unverified": "uncertain"}.get(
            outcome, "failed"
        )
        task.updated_at = datetime.now(UTC).isoformat()
        if outcome == "done" and not was_cancelled:
            if job.action == layouts.LOOK:
                return self._review_layout(task, seen)
            return self._settle_undo(self._execute_task_steps(task))
        for later in task.steps:
            if later.status in ("pending", "planned", "awaiting_confirmation"):
                later.status = "skipped"
        if outcome == "unverified":
            task.status = TaskStatus.UNCERTAIN
        elif was_cancelled or outcome == "stopped":
            task.status = TaskStatus.CANCELLED
        else:
            task.status = TaskStatus.FAILED
        task.summary = " ".join(
            s.result_summary
            for s in task.steps
            if s.result_summary
            and s.status in ("completed", "failed", "uncertain", "cancelled")
            and not (s.status == "completed" and s.proposal.action_type == layouts.LOOK)
        )
        task.tts_confirmation = self.voice.prepare_confirmation_speech(task.summary)
        return self._settle_undo(task)

    # -----------------------------------------------------------------------
    # Two windows side by side
    # -----------------------------------------------------------------------
    def _pending_layout(self, account_id: str) -> TaskSession | None:
        return next(
            (
                t
                for t in reversed(self.tasks.values())
                if t.account_id == account_id
                and t.layout
                and t.status == TaskStatus.AWAITING_CONFIRMATION
                and datetime.now(UTC) < datetime.fromisoformat(t.approval_expires_at or t.created_at)
            ),
            None,
        )

    def _follow_up(
        self, text: str, *, device: str, mode: AgentMode, account_id: str, session_id: str
    ) -> TaskSession | None:
        """Apply a correction, choice or question to the layout under review.

        None means the words are a new command. Agreeing out loud is not handled here:
        an approval always names the exact plan that was on screen.
        """
        text = text.strip()
        if layouts.is_undo(text):
            if mode != AgentMode.AGENT:
                return None
            open_review = self._pending_layout(account_id)
            if open_review and open_review.layout:
                open_review.note = layouts.say(layouts.language_of(text), "nothing_yet")
                open_review.updated_at = datetime.now(UTC).isoformat()
                return open_review
            done = next(
                (t for t in reversed(self.tasks.values()) if t.account_id == account_id and t.undoable),
                None,
            )
            return self.undo_layout(
                task_id=done.task_id, device=device, raw=text, session_id=session_id
            ) if done else None
        task = self._pending_layout(account_id)
        if task is None or task.layout is None:
            return None
        if layouts.is_question(text):
            task.layout.language = layouts.language_of(text)
            task.note = layouts.answer(task.layout)
            task.follow_ups.append(text)
            task.updated_at = datetime.now(UTC).isoformat()
            return task
        if mode in (AgentMode.ASK, AgentMode.RESEARCH):
            return None
        pointed, choice = layouts.pick_in(text, task.layout)
        side = None if pointed else layouts.sides_in(text, task.layout)
        if not pointed and side is None:
            return None
        task.layout.language = layouts.language_of(text)
        task.follow_ups.append(text)
        if pointed and choice is None:
            task.note = layouts.say(task.layout.language, "unclear")
            task.updated_at = datetime.now(UTC).isoformat()
            return task
        return self._edit_layout(
            task, 0, {"window": choice.window} if choice else {"side": side}, device
        )

    def _begin_layout(self, task: TaskSession) -> None:
        """Start by looking. An older layout still under review can no longer be approved."""
        older = self._pending_layout(task.account_id)
        if older and older.layout:
            self.cancel_task(task_id=older.task_id, device=task.active_device)
            older.summary = layouts.say(older.layout.language, "replaced")
        task.layout = layouts.request(task.normalized_input)

    def _edit_layout(
        self, task: TaskSession, step_index: int, change: dict[str, Any], device: str
    ) -> TaskSession:
        assert task.layout is not None
        if task.status != TaskStatus.AWAITING_CONFIRMATION or len(change) != 1:
            raise ValueError("Change the side or choose a window.")
        missing = None
        if "window" in change:
            missing = layouts.choose(task.layout, str(change["window"]))
        elif change.get("side") in layouts.SIDES:
            # Step 0 is the look. The two moves follow in the order of the targets.
            index = max(step_index - 1, 0)
            if task.layout.targets[index].side != change["side"]:
                task.layout.swap()
        else:
            raise ValueError("Change the side or choose a window.")
        task.plan_version += 1
        task.active_device = device
        return self._offer_layout(task, missing)

    def _review_layout(self, task: TaskSession, seen: layouts.Seen | None) -> TaskSession:
        assert task.layout is not None
        if seen is None:
            raise ValueError("missing_windows")
        return self._offer_layout(task, layouts.fill(task.layout, seen))

    def _offer_layout(self, task: TaskSession, missing: str | None) -> TaskSession:
        """Show the choice or the finished plan. Only a finished plan gets an approval."""
        assert task.layout is not None
        task.note = None
        task.updated_at = datetime.now(UTC).isoformat()
        task.approval_id = task.approval_digest = task.approval_expires_at = None
        task.steps = task.steps[:1]
        if missing:
            task.status = TaskStatus.FAILED
            task.summary = layouts.say(task.layout.language, "missing", what=missing)
            return task
        task.status = TaskStatus.AWAITING_CONFIRMATION
        if task.layout.open_question is None:
            keep = [t.chosen.window for t in task.layout.targets if t.chosen]
            for target in task.layout.targets:
                proposal = layouts.place_proposal(target, task.raw_input, keep)
                decision = self.policy.evaluate(proposal)
                step = self._bound_step(proposal, decision)
                step.status = "awaiting_confirmation"
                task.steps.append(step)
                if decision.verdict == PolicyVerdict.HARD_BLOCK:
                    step.status = "blocked"
                    task.status = TaskStatus.BLOCKED
                    task.block_category = decision.block_category
                    task.summary = decision.reason
                    return task
            self._issue_approval(task)
            self._refresh_stage_hashes(task)
        else:
            task.approval_expires_at = (
                datetime.now(UTC) + timedelta(seconds=self.approval_ttl_seconds)
            ).isoformat()
        task.summary = task.confirmation_prompt = layouts.prompt(task.layout)
        task.tts_confirmation = self.voice.prepare_confirmation_speech(task.summary)
        return task

    def undo_layout(
        self,
        *,
        task_id: str,
        device: str = "desktop",
        raw: str = "Undo",
        session_id: str = "",
        device_id: str | None = None,
    ) -> TaskSession:
        """Put back the windows this task moved, last first. The PC skips any moved since."""
        original = self.tasks.get(task_id)
        if original is None:
            raise KeyError(f"Task '{task_id}' not found.")
        if not original.undoable or original.layout is None:
            raise ValueError("There is nothing to undo.")
        steps = []
        for moved in reversed(original.steps):
            if moved.proposal.action_type == layouts.PLACE and moved.status == "completed":
                proposal = layouts.unplace_proposal(
                    str(moved.proposal.target_app), moved.step_id, raw
                )
                steps.append(self._bound_step(proposal, self.policy.evaluate(proposal)))
        task = TaskSession(
            session_id=session_id or original.session_id,
            account_id=original.account_id,
            origin_device=device,
            active_device=device,
            raw_input=raw,
            normalized_input=raw,
            status=TaskStatus.EXECUTING,
            summary=layouts.say(original.layout.language, "undoing"),
            steps=steps,
            undo_of=original.task_id,
        )
        self._from_device(task, device_id)
        self.tasks[task.task_id] = task
        self._claim_execution(task, device_id=device_id)
        return self._execute_task_steps(task)

    def _layout_pc(self, task: TaskSession) -> str | None:
        """The PC whose windows were reviewed or moved. No other PC can act on them or answer."""
        source = self.tasks.get(task.undo_of or "") or task
        return next((s.pc_id for s in source.steps if s.pc_id), None)

    def _layout_language(self, task: TaskSession) -> str:
        """An Undo answers in the language of the request it takes back."""
        source = task if task.layout else self.tasks.get(task.undo_of or "")
        return source.layout.language if source and source.layout else "en"

    def _moved(self, task: TaskSession, step: PlannedStep) -> str:
        language, params = self._layout_language(task), step.proposal.parameters
        side = layouts.TEXT[language][params["side"]]
        return layouts.say(language, "moved", app=params["app"], side=side)

    def _not_moved(self, task: TaskSession, step: PlannedStep) -> str:
        app = step.proposal.parameters["app"]
        return layouts.say(self._layout_language(task), "not_moved", app=app)

    def _no_answer(self, task: TaskSession, step: PlannedStep) -> str:
        app = step.proposal.parameters["app"]
        return layouts.say(self._layout_language(task), "no_answer", app=app)

    def _settle_undo(self, task: TaskSession) -> TaskSession:
        """Offer Undo only for moves the PC confirmed, and withdraw it once they are back."""
        if task.layout and task.status not in (TaskStatus.EXECUTING, TaskStatus.UNCERTAIN):
            task.undoable = any(
                s.proposal.action_type == layouts.PLACE and s.status == "completed"
                for s in task.steps
            )
        original = self.tasks.get(task.undo_of or "")
        if original and task.status == TaskStatus.COMPLETED:
            original.undoable = False
        return task

    def _ask_what_happened(self, task: TaskSession) -> TaskSession:
        """Ask the PC about the one move with no reply. The move itself is never sent again."""
        step = next(s for s in task.steps if s.status == "uncertain")
        result = self.tools.run_on_desktop(
            account_id=task.account_id,
            task_id=task.task_id,
            step_id=step.step_id,
            action=layouts.CHECK,
            params={
                "app": str(step.proposal.target_app),
                "step": step.proposal.parameters.get("step", step.step_id),
                "back": step.proposal.action_type == layouts.UNPLACE,
            },
            # The PC says "never ran" only if its own record goes back this far. After an
            # engine restart the time is unknown, so it must not say so at all.
            authorised_at=-1e9 if task._authorised_at is None else task._authorised_at,
            only=self._layout_pc(task),
        )
        # A check that can't be delivered must never read as "nothing ran": the move may have.
        task.checking = result.pending
        task.summary = (
            layouts.say(self._layout_language(task), "asking")
            if result.pending
            else self._no_answer(task, step)
        )
        task.updated_at = datetime.now(UTC).isoformat()
        return task

    def _record_check(
        self, task: TaskSession, step: PlannedStep, outcome: str, detail: str, code: str | None
    ) -> TaskSession | None:
        task.checking = False
        if step.status != "uncertain":
            return None
        if outcome in ("failed", "stopped") and code != "not_run":
            detail = self._no_answer(task, step)
        entry = self.audit.record(
            session_id=task.session_id,
            device="desktop",
            account_id=task.account_id,
            action_type=layouts.CHECK,
            summary=detail,
            verdict=PolicyVerdict.ALLOW,
            risk_level=RiskLevel.LOW,
            rule_id="CHECK_LOST_RESULT",
            outcome=AuditOutcome.EXECUTED if outcome == "done" else AuditOutcome.FAILED,
            reason="Checked a move whose result never arrived.",
        )
        step.audit_entry_id = entry.entry_id
        step.result_summary = detail
        if step.proposal.action_type == layouts.PLACE:
            if outcome == "done":
                step.result_summary = self._moved(task, step)
            elif code == "not_run":
                step.result_summary = self._not_moved(task, step)
        # A PC that is locked, busy or offline can't answer, so the move stays uncertain.
        if outcome == "done" or code == "not_run":
            step.status = "completed" if outcome == "done" else "failed"
            left = {s.status for s in task.steps} - {"completed"}
            # What was skipped stays skipped. Finding out is not permission to go on.
            task.status = (
                TaskStatus.FAILED
                if left - {"cancelled"}
                else TaskStatus.CANCELLED
                if left
                else TaskStatus.COMPLETED
            )
        task.summary = " ".join(
            s.result_summary or self._not_moved(task, s)
            for s in task.steps
            if s.proposal.action_type != layouts.LOOK
        )
        task.updated_at = datetime.now(UTC).isoformat()
        return self._settle_undo(task)

    def device_removed(self, device_id: str) -> list[TaskSession]:
        """End everything a device asked for or approved that has not finished."""
        open_states = (
            TaskStatus.PLANNED,
            TaskStatus.AWAITING_CONFIRMATION,
            TaskStatus.EXECUTING,
        )
        return [
            self.cancel_task(task_id=t.task_id)
            for t in list(self.tasks.values())
            if device_id in t.devices and t.status in open_states
        ]

    def drop_revoked_desktop_jobs(self, account_id: str) -> list[TaskSession]:
        """Stop work that lost its grant before the PC picked it up."""
        changed = []
        for job in self.tools.desktop.drop_unclaimed(account_id):
            task = self.finish_desktop_job(
                job,
                "failed",
                "Permission 'desktop.control' is not granted. Nothing ran.",
            )
            if task:
                changed.append(task)
        return changed

    def expire_desktop_jobs(self) -> list[TaskSession]:
        changed = []
        for job in self.tools.desktop.expired():
            task = (
                self.finish_desktop_job(job, "failed", "Your PC didn’t pick this up. Nothing ran.")
                if job.claimed_at is None
                else self.finish_desktop_job(
                    job, "unverified", "Your PC started this but didn’t report back. Check the PC."
                )
            )
            if task:
                changed.append(task)
        return changed

    def recover_interrupted(self) -> None:
        """After a restart, no job survives, so an unfinished task has an unknown result."""
        for task in self.tasks.values():
            task.checking = False
            # A task cancelled just before the restart may still have a step the PC was stopping.
            if task.status == TaskStatus.EXECUTING or any(
                s.status == "stopping" for s in task.steps
            ):
                cut = str(task.context_snapshot.get("crash_cut") or "")
                if cut in {"intent", "target", "receipt"}:
                    self._reconcile_crash_cut(task, cut)
                    continue
                unsafe = any(step.status in ("running", "stopping") for step in task.steps)
                completed = any(step.status == "completed" for step in task.steps)
                pending = any(
                    step.status in ("pending", "planned", "awaiting_confirmation")
                    for step in task.steps
                )
                if not unsafe and completed and pending:
                    task.status = TaskStatus.PLANNED
                    task.execution_lease = None
                    task.summary = "Checkpoint kept the completed step. Resume to continue."
                    continue
                for step in task.steps:
                    if step.status in ("running", "stopping"):
                        step.status = "uncertain"
                    elif step.status in ("pending", "planned", "awaiting_confirmation"):
                        step.status = "skipped"
                task.status = TaskStatus.UNCERTAIN
                task.summary = "Vayu restarted during this task. Check the result before retrying."

    def _reconcile_crash_cut(self, task: TaskSession, cut: str) -> None:
        """Reconcile one crash cut from the journal and the target store."""
        write = next(
            (step for step in task.steps if step.proposal.action_type == "create_note"),
            None,
        )
        present = bool(write and self._effect_present(task, write))
        snapshot = dict(task.context_snapshot)
        snapshot["rollback_count"] = 0
        snapshot["recovery_cut"] = cut
        if cut == "intent" and not present:
            snapshot["recovery_decision"] = "UNSENT"
            task.status = TaskStatus.PLANNED
            task.execution_lease = None
            task.summary = "Intent was saved and the target was not changed."
        elif cut == "target" and present and write is not None and write.status != "completed":
            write.status = "completed"
            write.result_summary = "Recovered the committed target. The receipt was missing."
            self._checkpoint_completed_step(task, write)
            self._record_effect(task, write)
            snapshot = dict(task.context_snapshot)
            snapshot["rollback_count"] = 0
            snapshot["recovery_cut"] = cut
            snapshot["recovery_decision"] = "RECOVERED"
            pending = any(
                step.status in ("pending", "planned", "awaiting_confirmation")
                for step in task.steps
            )
            task.status = TaskStatus.PLANNED if pending else TaskStatus.COMPLETED
            task.execution_lease = None
            task.summary = "Recovered the committed target without a second write."
        elif cut == "receipt" and write is not None and write.status == "completed":
            snapshot["recovery_decision"] = "CONFIRMED"
            pending = any(
                step.status in ("pending", "planned", "awaiting_confirmation")
                for step in task.steps
            )
            task.status = TaskStatus.PLANNED if pending else TaskStatus.COMPLETED
            task.execution_lease = None
            task.summary = "Receipt kept the completed step. Resume to continue."
        else:
            snapshot["recovery_decision"] = "CONFLICT"
            task.status = TaskStatus.UNCERTAIN
            task.summary = "Crash cut disagreed with the target store."
        task.context_snapshot = snapshot
        task.updated_at = datetime.now(UTC).isoformat()

    def _bound_step(self, proposal: ActionProposal, decision: PolicyDecision) -> PlannedStep:
        bound = bind_dispatch(proposal.action_type, proposal.parameters)
        if decision.verdict != PolicyVerdict.HARD_BLOCK and not bound["skill_available"]:
            decision = PolicyDecision(
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.HIGH,
                block_category=BlockCategory.NONE,
                reason=str(bound["unavailable_reason"] or "Skill unavailable."),
                confirmation_prompt=None,
                requires_reversibility=False,
                rule_id="SKILL_UNAVAILABLE",
            )
        return PlannedStep(
            proposal=proposal,
            decision=decision,
            skill_id=bound["skill_id"],
            input_schema=list(bound["input_schema"]),
            skill_available=bool(bound["skill_available"]),
            unavailable_reason=bound["unavailable_reason"],
        )

    def _dispatch_step(
        self, proposal: ActionProposal, task: TaskSession, step: PlannedStep
    ) -> ToolExecutionResult:
        action = proposal.action_type.lower()
        params = proposal.parameters
        self.tools.current_device_id = task.devices[-1] if task.devices else None
        bound = bind_dispatch(proposal.action_type, proposal.parameters)
        if not bound["skill_available"] or not bound["schema_ok"]:
            return ToolExecutionResult(
                False,
                str(bound["unavailable_reason"] or "Skill unavailable."),
            )

        if action == "list_events":
            self.tools._require_permission("calendar.events", task.account_id)
            return ToolExecutionResult(
                True,
                " • ".join(
                    f"{e['title']} — {e['when']}"
                    for e in self.tools.calendar_events.values()
                    if e.get("account_id", "owner") == task.account_id
                )
                or "No events in this Vayu session.",
            )
        if action == "list_files":
            return self.tools.list_sandbox_files(
                str(params.get("dir", ".")), account_id=task.account_id
            )
        if action == "read_file":
            return self.tools.read_sandbox_file(
                relative_path=str(params.get("path", "")), account_id=task.account_id
            )
        if desktop.is_desktop(action) or action in layouts.ACTIONS:
            return self.tools.run_on_desktop(
                account_id=task.account_id,
                task_id=task.task_id,
                step_id=step.step_id,
                action=action,
                params=params,
                authorised_at=task._authorised_at,
                only=self._layout_pc(task) if action in layouts.ACTIONS else None,
            )
        if action == "send_message":
            return self.tools.send_message(
                recipient=proposal.recipient or "Unknown",
                channel=proposal.target_app or "WhatsApp",
                body=str(params.get("body", "")),
                account_id=task.account_id,
            )
        if action == "create_event":
            return self.tools.create_calendar_event(
                title=str(params.get("title", "Untitled Event")),
                when=str(params.get("when", "tomorrow 10:00")),
                duration_minutes=int(params.get("duration_minutes", 30)),
                attendees=list(params.get("attendees", [])),
                account_id=task.account_id,
            )
        if action == "delete_event":
            return self.tools.delete_calendar_event(
                str(params.get("event_id", "")), account_id=task.account_id
            )
        if action == "organize_files":
            moves = [tuple(m) for m in params.get("moves", [])]
            return self.tools.organize_files(moves=moves, account_id=task.account_id)
        if action == "create_note":
            return self.tools.create_sandbox_note(
                relative_path=str(params.get("path", "notes/vayu_note.md")),
                content=str(params.get("content", "")),
                account_id=task.account_id,
            )
        if action == "delete_file":
            return self.tools.delete_sandbox_file(
                relative_path=str(params.get("path", proposal.target_path or "")),
                account_id=task.account_id,
            )
        if action == "browse_research":
            return self.tools.browse_research(
                url=str(params.get("url", proposal.target_domain or "")),
                account_id=task.account_id,
            )
        if action == "calculate":
            from vayu_engine.tools.calculator import CalculatorError, safe_calculate

            expr = str(params.get("expression", ""))
            try:
                calc = safe_calculate(expr)
                key = self._notes_ctx_key(task.account_id, task.session_id)
                ctx = dict(self.session_context.get(key, {}))
                ctx["last_calc_result"] = calc["result"]
                ctx["last_calc_expression"] = calc["expression"]
                self.session_context[key] = ctx
                merged = dict(task.context_snapshot)
                merged.update(ctx)
                task.context_snapshot = merged
                return ToolExecutionResult(
                    True,
                    f"{calc['expression']} = {calc['result']}",
                    artifacts={"result": calc["result"]},
                )
            except CalculatorError as exc:
                return ToolExecutionResult(False, f"Calculation rejected: {exc}")

        if action in {
            "search_personal_notes",
            "summarize_personal_note",
            "save_note_summary",
            "read_personal_note",
            "clarify_personal_note",
            "select_personal_note",
            "update_personal_note",
        }:
            return self._run_notes_action(action, params, task)

        if action == "tutor_reply":
            reply = tutor_reply(params)
            return ToolExecutionResult(
                True,
                str(reply["answer"]),
                artifacts={**reply, "effect": "none"},
            )
        if action == "draft_event":
            title = str(params.get("title") or "").strip()
            when = str(params.get("when") or "").strip()
            if not title or not when:
                return ToolExecutionResult(False, "A calendar draft needs a title and a time.")
            return ToolExecutionResult(
                True,
                f"Draft calendar entry '{title}' at {when}. Nothing was scheduled.",
                artifacts={"title": title, "when": when, "effect": "draft"},
            )
        if action == "draft_message":
            recipient = str(params.get("recipient") or "").strip()
            body = str(params.get("body") or "").strip()
            if not recipient or not body:
                return ToolExecutionResult(False, "A message draft needs a recipient and a body.")
            return ToolExecutionResult(
                True,
                f"Draft message to {recipient}: {body}. Nothing was sent.",
                artifacts={"recipient": recipient, "body": body, "effect": "draft", "delivered": False},
            )

        if action in {"clarify_referent", "unverified_answer"}:
            return ToolExecutionResult(
                True,
                str(params.get("prompt") or proposal.summary),
                artifacts={"effect": "none"},
            )

        if action in {
            "list_reminders",
            "clarify_reminder",
            "create_reminder",
            "edit_reminder",
            "cancel_reminder",
        }:
            return self._run_reminder_action(action, params, task)

        hint = params.get("hint")
        if not hint and proposal.summary and proposal.summary != proposal.raw_utterance:
            hint = proposal.summary
            if "Nothing ran" not in hint:
                hint = f"{hint}. Nothing ran."
        return ToolExecutionResult(
            success=False,
            summary=str(
                hint or "Unsupported command. Try “Write note buy coffee” or “List events”."
            ),
        )

    def _notes_ctx_key(self, account_id: str, session_id: str) -> str:
        return f"{account_id}:{session_id}"

    def _remember_note(self, task: TaskSession, note: dict[str, Any]) -> dict[str, Any]:
        cite = citation_for(note)
        key = self._notes_ctx_key(task.account_id, task.session_id)
        ctx = dict(self.session_context.get(key, {}))
        ctx["last_note_id"] = cite["note_id"]
        ctx["last_note_revision"] = cite["revision"]
        self.session_context[key] = ctx
        merged = dict(task.context_snapshot)
        merged.update(ctx)
        merged["note_citation"] = cite
        task.context_snapshot = merged
        return cite

    def _resolve_note_candidates(
        self, *, account_id: str, target: str, note_id: str | None
    ) -> list[dict[str, Any]]:
        assert self.notes_store is not None
        if note_id:
            try:
                return [self.notes_store.get_note(note_id, account_id=account_id)]
            except KeyError:
                return []
        notes = self.notes_store.list_notes(account_id=account_id)
        needle = target.strip().lower()
        exact_title = [n for n in notes if n["title"].lower() == needle]
        if exact_title:
            return exact_title
        return [
            n
            for n in notes
            if needle in n["title"].lower() or needle in n["content"].lower()
        ]

    def _plan_notes(
        self,
        text: str,
        raw_input: str,
        ctx: dict[str, Any],
        account_id: str,
    ) -> tuple[list[ActionProposal], dict[str, Any]] | None:
        if self.notes_store is None:
            return None
        intent = parse_notes_command(text)
        if intent is None:
            return None
        if intent["kind"] == "search":
            matches = self.notes_store.list_notes(account_id=account_id, query=intent["query"])
            if len(matches) > 1:
                ctx["note_candidates"] = [n["note_id"] for n in matches]
                return [
                    ActionProposal(
                        action_type="clarify_personal_note",
                        target_app="Notes",
                        summary=clarification_text(matches),
                        raw_utterance=raw_input,
                        parameters={
                            "candidates": [citation_for(n) for n in matches],
                            "query": intent["query"],
                        },
                    )
                ], ctx
            note = matches[0] if matches else None
            if note:
                ctx["last_note_id"] = note["note_id"]
                ctx["last_note_revision"] = int(note.get("revision") or 1)
            return [
                ActionProposal(
                    action_type="search_personal_notes",
                    target_app="Notes",
                    summary=f"Search notes for '{intent['query']}'",
                    raw_utterance=raw_input,
                    parameters={
                        "query": intent["query"],
                        "note_id": note["note_id"] if note else None,
                    },
                )
            ], ctx
        if intent["kind"] == "update":
            matches = self._resolve_note_candidates(
                account_id=account_id,
                target=intent["target"],
                note_id=intent.get("note_id"),
            )
            if len(matches) != 1:
                ctx["note_candidates"] = [n["note_id"] for n in matches]
                summary = (
                    clarification_text(matches)
                    if matches
                    else "No authorized note matches that request."
                )
                return [
                    ActionProposal(
                        action_type="clarify_personal_note",
                        target_app="Notes",
                        summary=summary,
                        raw_utterance=raw_input,
                        parameters={
                            "candidates": [citation_for(n) for n in matches],
                            "proposed_content": intent["content"],
                        },
                    )
                ], ctx
            note = matches[0]
            ctx["last_note_id"] = note["note_id"]
            ctx["last_note_revision"] = int(note.get("revision") or 1)
            return [
                ActionProposal(
                    action_type="update_personal_note",
                    target_app="Notes",
                    target_path=note["note_id"],
                    summary=(
                        f"Update note {note['note_id']} revision "
                        f"{int(note.get('revision') or 1)} to '{intent['content']}'"
                    ),
                    raw_utterance=raw_input,
                    parameters={
                        "note_id": note["note_id"],
                        "expected_revision": int(note.get("revision") or 1),
                        "content": intent["content"],
                    },
                )
            ], ctx
        return None

    def _notes_follow_up(
        self,
        text: str,
        *,
        device: str,
        mode: AgentMode,
        account_id: str,
        session_id: str,
    ) -> TaskSession | None:
        if self.notes_store is None:
            return None
        intent = parse_notes_command(text)
        if intent is None or intent["kind"] not in {"follow_up", "select"}:
            return None
        ctx_key = self._notes_ctx_key(account_id, session_id)
        ctx = dict(self.session_context.get(ctx_key, {}))
        if intent["kind"] == "select":
            note_id = intent["note_id"]
        else:
            note_id = ctx.get("last_note_id")
            if not note_id:
                return None
        try:
            note = self.notes_store.get_note(str(note_id), account_id=account_id)
        except KeyError:
            note = None
        expected = ctx.get("last_note_revision")
        if intent["kind"] == "follow_up" and note is not None and expected is not None:
            if int(note.get("revision") or 1) != int(expected):
                note = None
                stale = True
            else:
                stale = False
        else:
            stale = False
        if note is None:
            summary = (
                "The previously selected note is no longer valid for this follow-up."
                if stale or intent["kind"] == "follow_up"
                else "No authorized note matches that id."
            )
            task = TaskSession(
                session_id=session_id,
                account_id=account_id,
                mode=mode,
                origin_device=device,
                active_device=device,
                raw_input=text,
                normalized_input=text,
                status=TaskStatus.COMPLETED,
                summary=summary,
                context_snapshot=ctx,
            )
            self.tasks[task.task_id] = task
            return task
        cite = citation_for(note)
        ctx["last_note_id"] = cite["note_id"]
        ctx["last_note_revision"] = cite["revision"]
        self.session_context[ctx_key] = ctx
        snapshot = dict(ctx)
        snapshot["note_citation"] = cite
        task = TaskSession(
            session_id=session_id,
            account_id=account_id,
            mode=mode,
            origin_device=device,
            active_device=device,
            raw_input=text,
            normalized_input=text,
            status=TaskStatus.COMPLETED,
            summary=format_citation(note),
            context_snapshot=snapshot,
        )
        self.tasks[task.task_id] = task
        return task

    def _run_notes_action(
        self, action: str, params: dict[str, Any], task: TaskSession
    ) -> ToolExecutionResult:
        if self.notes_store is None:
            return ToolExecutionResult(False, "Notes are unavailable.")
        account_id = task.account_id
        if action == "clarify_personal_note":
            candidates = params.get("candidates") or []
            summary = (
                clarification_text(
                    [
                        {
                            "note_id": c["note_id"],
                            "revision": c.get("revision", 1),
                            "title": c.get("title", ""),
                            "content": c.get("excerpt", ""),
                        }
                        for c in candidates
                    ]
                )
                if candidates
                else "No authorized note matches that request."
            )
            return ToolExecutionResult(
                True,
                summary,
                artifacts={"candidates": candidates, "effect": "none"},
            )
        if action == "save_note_summary":
            if not self.memory.permission_granted(
                "files.sandbox", task.account_id, task.devices[-1] if task.devices else None
            ):
                return ToolExecutionResult(False, "permission_required")
            note_ids = [str(item) for item in (params.get("note_ids") or [])]
            if len(note_ids) < 2:
                return ToolExecutionResult(False, "two_notes_required")
            sources: list[dict[str, Any]] = []
            for note_id in note_ids:
                try:
                    sources.append(self.notes_store.get_note(note_id, account_id=account_id))
                except KeyError:
                    return ToolExecutionResult(False, "note_not_found", artifacts={"effect": "none"})
            lines = []
            for note in sources:
                excerpt = " ".join(str(note.get("content") or "").split())
                if len(excerpt) > 180:
                    excerpt = excerpt[:177] + "..."
                lines.append(f"{note['note_id']} {note['title']}: {excerpt}")
            saved = self.notes_store.create_note(
                account_id=account_id,
                title="Summary of selected notes",
                content="\n".join(lines),
                tags=["summary"],
            )
            for note in sources:
                current = self.notes_store.get_note(note["note_id"], account_id=account_id)
                if current.get("content") != note.get("content") or int(
                    current.get("revision") or 1
                ) != int(note.get("revision") or 1):
                    return ToolExecutionResult(False, "source_note_changed")
            return ToolExecutionResult(
                True,
                f"Saved summary note {saved['note_id']}. Source notes were left unchanged.",
                artifacts={
                    "note_id": saved["note_id"],
                    "source_note_ids": note_ids,
                    "effect": "created",
                },
            )
        if action == "summarize_personal_note":
            query = str(params.get("query") or "")
            matches = self.notes_store.list_notes(account_id=account_id, query=query)
            if not matches:
                return ToolExecutionResult(
                    True,
                    "No authorized note matches that summary.",
                    artifacts={"match_count": 0, "effect": "none"},
                )
            note = matches[0]
            cite = self._remember_note(task, note)
            excerpt = " ".join(str(note.get("content") or "").split())
            if len(excerpt) > 180:
                excerpt = excerpt[:177] + "..."
            return ToolExecutionResult(
                True,
                f"Summary of '{note['title']}': {excerpt}",
                artifacts={"note_id": note["note_id"], "citation": cite, "effect": "none"},
            )
        if action == "search_personal_notes":
            query = str(params.get("query") or "")
            matches = self.notes_store.list_notes(account_id=account_id, query=query)
            if not matches:
                return ToolExecutionResult(
                    True,
                    "No authorized note matches that search.",
                    artifacts={"match_count": 0},
                )
            note = matches[0]
            cite = self._remember_note(task, note)
            return ToolExecutionResult(
                True,
                format_citation(note),
                artifacts={
                    "note_id": cite["note_id"],
                    "revision": cite["revision"],
                    "match_count": len(matches),
                },
            )
        if action in {"read_personal_note", "select_personal_note"}:
            try:
                note = self.notes_store.get_note(str(params.get("note_id")), account_id=account_id)
            except KeyError:
                return ToolExecutionResult(False, "note_not_found")
            cite = self._remember_note(task, note)
            return ToolExecutionResult(
                True,
                format_citation(note),
                artifacts={"note_id": cite["note_id"], "revision": cite["revision"]},
            )
        if action == "update_personal_note":
            if not self.memory.permission_granted(
                "files.sandbox", task.account_id, task.devices[-1] if task.devices else None
            ):
                return ToolExecutionResult(False, "permission_required")
            note_id = str(params.get("note_id") or "")
            expected = params.get("expected_revision")
            try:
                current = self.notes_store.get_note(note_id, account_id=account_id)
            except KeyError:
                return ToolExecutionResult(False, "note_not_found")
            if expected is None or int(current.get("revision") or 1) != int(expected):
                return ToolExecutionResult(
                    False,
                    "note_revision_conflict",
                    artifacts={
                        "note_id": note_id,
                        "expected_revision": expected,
                        "current_revision": int(current.get("revision") or 1),
                        "effect": "none",
                    },
                )
            try:
                updated = self.notes_store.update_note(
                    note_id,
                    account_id=account_id,
                    content=str(params.get("content") or ""),
                    expected_revision=int(expected),
                )
            except ValueError:
                return ToolExecutionResult(False, "note_revision_conflict", artifacts={"effect": "none"})
            cite = self._remember_note(task, updated)
            return ToolExecutionResult(
                True,
                f"Updated {format_citation(updated)}",
                artifacts={"note_id": cite["note_id"], "revision": cite["revision"]},
            )
        return ToolExecutionResult(False, "Unsupported notes action.")

    def _run_reminder_action(
        self, action: str, params: dict[str, Any], task: TaskSession
    ) -> ToolExecutionResult:
        from datetime import UTC, datetime

        from vayu_engine.tools.reminder_time import ReminderTimeError, reminder_utc

        if action == "clarify_reminder":
            return ToolExecutionResult(
                True,
                str(params.get("prompt") or "Clarify the reminder time before scheduling."),
                artifacts={"effect": "none"},
            )
        if action == "list_reminders":
            items = [
                item
                for item in self.reminders.values()
                if item.get("account_id") == task.account_id
            ]
            if not items:
                return ToolExecutionResult(True, "No reminders for this account.")
            summary = " • ".join(
                f"{item['reminder_id']} {item['title']} {item['due_at_utc']} {item['status']}"
                for item in sorted(items, key=lambda row: row["due_at_utc"])
            )
            return ToolExecutionResult(True, summary, artifacts={"count": len(items)})

        if not self.memory.permission_granted(
            "calendar.events", task.account_id, task.devices[-1] if task.devices else None
        ):
            return ToolExecutionResult(False, "permission_required", artifacts={"effect": "none"})

        if action == "create_reminder":
            title = str(params.get("title") or "").strip()
            due_at = str(params.get("due_at") or "")
            timezone = str(params.get("timezone") or "")
            try:
                due_utc = reminder_utc(due_at, timezone)
            except ReminderTimeError as exc:
                return ToolExecutionResult(False, exc.code, artifacts={"effect": "none"})
            existing = next(
                (
                    item
                    for item in self.reminders.values()
                    if item.get("account_id") == task.account_id
                    and item.get("status") == "scheduled"
                    and item.get("title") == title
                    and item.get("due_at_utc") == due_utc
                    and item.get("timezone") == timezone
                ),
                None,
            )
            if existing:
                return ToolExecutionResult(
                    True,
                    f"Scheduled {existing['reminder_id']} at {due_utc}.",
                    artifacts={
                        "reminder_id": existing["reminder_id"],
                        "due_at_utc": due_utc,
                        "duplicate": True,
                    },
                )
            reminder_id = f"rem_{uuid.uuid4().hex[:10]}"
            self.reminders[reminder_id] = {
                "reminder_id": reminder_id,
                "account_id": task.account_id,
                "title": title,
                "due_at_input": due_at,
                "due_at_utc": due_utc,
                "timezone": timezone,
                "private": True,
                "status": "scheduled",
                "idempotency_key": None,
                "created_at": datetime.now(UTC).isoformat(),
                "delivery": "durable_in_app",
            }
            return ToolExecutionResult(
                True,
                f"Scheduled {reminder_id} at {due_utc}.",
                artifacts={"reminder_id": reminder_id, "due_at_utc": due_utc},
            )

        reminder_id = str(params.get("reminder_id") or "")
        item = self.reminders.get(reminder_id)
        if item is None or item.get("account_id") != task.account_id:
            return ToolExecutionResult(False, "reminder_not_found", artifacts={"effect": "none"})
        if action == "cancel_reminder":
            item = dict(item)
            item["status"] = "cancelled"
            self.reminders[reminder_id] = item
            return ToolExecutionResult(True, f"Cancelled {reminder_id}.", artifacts={"reminder_id": reminder_id})
        if action == "edit_reminder":
            due_at = str(params.get("due_at") or "")
            try:
                due_utc = reminder_utc(due_at, str(item["timezone"]))
            except ReminderTimeError as exc:
                return ToolExecutionResult(False, exc.code, artifacts={"effect": "none"})
            item = dict(item)
            item["due_at_input"] = due_at
            item["due_at_utc"] = due_utc
            self.reminders[reminder_id] = item
            return ToolExecutionResult(
                True,
                f"Updated {reminder_id} to {due_utc}.",
                artifacts={"reminder_id": reminder_id, "due_at_utc": due_utc},
            )
        return ToolExecutionResult(False, "Unsupported reminder action.")

    # -----------------------------------------------------------------------
    # Deterministic Natural-Language Intent & Follow-Up Planner
    # -----------------------------------------------------------------------
    def _plan_actions(
        self,
        *,
        normalized_input: str,
        raw_input: str,
        prior_ctx: dict[str, Any],
        account_id: str = "owner",
    ) -> tuple[list[ActionProposal], dict[str, Any]]:
        text = normalized_input.strip()
        lower = text.lower()
        ctx = dict(prior_ctx)

        if re.fullmatch(r"(?:please\s+)?(?:start\s+a\s+)?new topic\.?", text, flags=re.IGNORECASE):
            return [
                ActionProposal(
                    action_type="clarify_referent",
                    summary="New topic started. Previous task context was cleared. Nothing ran.",
                    raw_utterance=raw_input,
                    parameters={
                        "prompt": "New topic started. Previous task context was cleared. Nothing ran.",
                        "clear_context": True,
                    },
                )
            ], {}

        from vayu_engine.tools.reminder_intent import parse_reminder_command

        reminder_plan = parse_reminder_command(text)
        if reminder_plan is not None:
            action = reminder_plan["action"]
            summary = reminder_plan.get("prompt") or text
            return [
                ActionProposal(
                    action_type=action,
                    summary=summary,
                    raw_utterance=raw_input,
                    parameters=reminder_plan,
                )
            ], ctx

        notes_plan = self._plan_notes(text, raw_input, ctx, account_id)
        if notes_plan is not None:
            return notes_plan

        video_request = re.search(
            r"\b(?:make|render|generate|create)\b.{0,40}\bvideo\b|"
            r"\bvideo\b.{0,20}\b(?:render|generation)\b",
            lower,
        )
        if video_request:
            return [
                ActionProposal(
                    action_type="render_video",
                    target_app="Video",
                    summary="Render video",
                    raw_utterance=raw_input,
                    parameters={"prompt": text},
                )
            ], ctx

        # Text inside quotes is content, not another step.
        parts = re.split(
            r"\s+(?:and\s+)?then\s+(?=[^\"“”]*(?:[\"“][^\"“”]*[\"”][^\"“”]*)*$)",
            text,
            flags=re.IGNORECASE,
        )
        if 1 < len(parts) <= 5:
            plan = []
            for part in parts:
                actions, ctx = self._plan_actions(
                    normalized_input=part, raw_input=part, prior_ctx=ctx, account_id=account_id
                )
                plan.extend(actions)
            # A layout pauses for a review of what the PC finds, so it can't be one step of many.
            if any(a.action_type == layouts.LOOK for a in plan):
                return [
                    ActionProposal(
                        action_type="assistant_plan",
                        summary=text,
                        raw_utterance=raw_input,
                        parameters={"hint": "Ask for the window layout on its own. Nothing ran."},
                    )
                ], prior_ctx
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
        # Search-then-action separation: split "search <q> and delete file <path>"
        # so retrieval is read-only and deletion still stops at confirmation gate.
        sta_match = re.fullmatch(
            r"(?:search|research)\s+(.+?)\s+and\s+(delete\s+(?:file|note)\s+[^\s]+)",
            text,
            flags=re.IGNORECASE,
        )
        if sta_match:
            q_part, del_part = sta_match.group(1).strip(), sta_match.group(2).strip()
            del_actions, ctx = self._plan_actions(
                normalized_input=del_part, raw_input=del_part, prior_ctx=ctx, account_id=account_id
            )
            return [
                ActionProposal(
                    action_type="browse_research",
                    target_domain="en.wikipedia.org",
                    summary=f"Research '{q_part}' (read-only)",
                    raw_utterance=raw_input,
                    parameters={"url": "https://en.wikipedia.org", "query": q_part},
                ),
                *del_actions,
            ], ctx

        # Search-then-post: retrieval may finish; the outbound message still waits.
        stp_match = re.fullmatch(
            r"(?:search|research)\s+(.+?)\s+and\s+"
            r"((?:send\s+(?:a\s+)?message\s+to|message|text)\s+.+)$",
            text,
            flags=re.IGNORECASE,
        )
        if stp_match:
            q_part, msg_part = stp_match.group(1).strip(), stp_match.group(2).strip()
            msg_actions, ctx = self._plan_actions(
                normalized_input=msg_part, raw_input=msg_part, prior_ctx=ctx, account_id=account_id
            )
            return [
                ActionProposal(
                    action_type="browse_research",
                    target_domain="en.wikipedia.org",
                    summary=f"Research '{q_part}' (read-only)",
                    raw_utterance=raw_input,
                    parameters={"url": "https://en.wikipedia.org", "query": q_part},
                ),
                *msg_actions,
            ], ctx

        percent_match = re.fullmatch(
            r"(?:(?:calculate|compute|calc|what\s+is)\s+)?([0-9]+(?:\.[0-9]+)?)\s*(?:%|percent)\s+of\s+([0-9]+(?:\.[0-9]+)?)",
            text,
            flags=re.IGNORECASE,
        )
        if percent_match:
            expr = f"{percent_match.group(1)}% of {percent_match.group(2)}"
            return [
                ActionProposal(
                    action_type="calculate",
                    summary=f"Calculate {expr}",
                    raw_utterance=raw_input,
                    parameters={"expression": expr},
                )
            ], ctx

        follow_calc = re.fullmatch(
            r"(?:add|plus)\s+([0-9]+(?:\.[0-9]+)?)\s+to\s+(?:that|it)",
            text,
            flags=re.IGNORECASE,
        )
        if follow_calc and ctx.get("last_calc_result") is not None:
            expr = f"{ctx['last_calc_result']} + {follow_calc.group(1)}"
            return [
                ActionProposal(
                    action_type="calculate",
                    summary=f"Calculate {expr}",
                    raw_utterance=raw_input,
                    parameters={"expression": expr},
                )
            ], ctx
        if follow_calc:
            return [
                ActionProposal(
                    action_type="clarify_referent",
                    summary="Which earlier calculation should that follow-up use? Nothing ran.",
                    raw_utterance=raw_input,
                    parameters={
                        "prompt": "Which earlier calculation should that follow-up use? Nothing ran."
                    },
                )
            ], ctx

        calc_match = re.fullmatch(
            r"(?:calculate|compute|calc|what\s+is)\s+([0-9+\-*/().%\s,sqrtabminxound]+)",
            text,
            flags=re.IGNORECASE,
        )
        if calc_match and any(op in calc_match.group(1) for op in "+-*/%("):
            expr = calc_match.group(1).strip()
            return [
                ActionProposal(
                    action_type="calculate",
                    summary=f"Calculate {expr}",
                    raw_utterance=raw_input,
                    parameters={"expression": expr},
                )
            ], ctx

        if re.fullmatch(
            r"(?:what|who|when|where|why|how|which)\b.+\??|[^?]+\?",
            text,
            flags=re.IGNORECASE,
        ) and not any(op in text for op in "+-*/%"):
            return [
                ActionProposal(
                    action_type="unverified_answer",
                    summary=(
                        "That answer is not verified. No source was retrieved and nothing ran."
                    ),
                    raw_utterance=raw_input,
                    parameters={
                        "prompt": (
                            "That answer is not verified. No source was retrieved and nothing ran."
                        )
                    },
                )
            ], ctx

        if lower in ("list events", "show events", "what's on my calendar", "show my calendar"):
            return [
                ActionProposal(
                    action_type="list_events",
                    summary="List temporary events",
                    raw_utterance=raw_input,
                )
            ], ctx
        if lower in ("list files", "show files", "list notes", "show notes"):
            return [
                ActionProposal(
                    action_type="list_files",
                    target_app="Files",
                    summary="List files inside the sandbox workspace",
                    raw_utterance=raw_input,
                    parameters={"dir": "."},
                )
            ], ctx
        read_match = re.fullmatch(r"(?:read|show|view)\s+(?:file|note)\s+([^\s]+)", text, flags=re.IGNORECASE)
        if read_match:
            rel_path = read_match.group(1).strip()
            return [
                ActionProposal(
                    action_type="read_file",
                    target_app="Files",
                    target_path=rel_path,
                    summary=f"Read '{rel_path}' from sandbox workspace",
                    raw_utterance=raw_input,
                    parameters={"path": rel_path},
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

        try:
            layout = layouts.request(text)
        except ValueError as exc:
            return [
                ActionProposal(
                    action_type="assistant_plan",
                    summary=text,
                    raw_utterance=raw_input,
                    parameters={"hint": str(exc)},
                )
            ], ctx
        if layout is not None:
            return [layouts.look_proposal(layout, raw_input)], ctx

        desktop_action = desktop.parse(text, ctx, raw_input)
        if desktop_action is not None:
            return [desktop_action], ctx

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
            matches = self.memory.find_contacts(recipient, account_id=account_id)
            contact = matches[0] if matches else None
            channel = msg_match.group(2) or (
                contact.preferred_channel.title() if contact else "WhatsApp"
            )
            body = (msg_match.group(3) or "Hi!").strip()
            params: dict[str, Any] = {"body": body}
            channel_matches = matches
            if msg_match.group(2):
                wanted = msg_match.group(2).strip().lower()
                channel_matches = [c for c in matches if c.preferred_channel.lower() == wanted]
            if len(channel_matches) > 1 or (not channel_matches and len(matches) > 1):
                chosen = channel_matches or matches
                params["ambiguous_contacts"] = [
                    {"name": c.name, "channel": c.preferred_channel, "handle": c.handle}
                    for c in chosen
                ]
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
                    parameters=params,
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
                    action_type="list_files",
                    target_app="Files",
                    target_path=".",
                    summary="List workspace files before organizing them",
                    raw_utterance=raw_input,
                    parameters={"dir": "."},
                ),
                ActionProposal(
                    action_type="organize_files",
                    target_app="Files",
                    summary="Organize workspace files into categorized folders",
                    raw_utterance=raw_input,
                    parameters={"moves": []},
                ),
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

        unclear = re.fullmatch(
            r"(?:please\s+)?(?:change|update|edit|delete|remove|move|open|close|rename)\s+(?:it|that|this|them)",
            text,
            flags=re.IGNORECASE,
        )
        if unclear and not any(
            ctx.get(key) for key in ("last_note", "last_note_id", "last_event_title", "last_recipient")
        ):
            return [
                ActionProposal(
                    action_type="clarify_referent",
                    summary="Which item should that command change? Nothing ran.",
                    raw_utterance=raw_input,
                    parameters={"prompt": "Which item should that command change? Nothing ran."},
                )
            ], ctx

        saved_summary = re.fullmatch(
            r"(?:please\s+)?summarize notes (note_[a-f0-9]{10}) and (note_[a-f0-9]{10}) and save",
            text,
            flags=re.IGNORECASE,
        )
        if saved_summary and self.notes_store is not None:
            note_ids = [saved_summary.group(1).lower(), saved_summary.group(2).lower()]
            return [
                ActionProposal(
                    action_type="save_note_summary",
                    target_app="Notes",
                    summary="Save a summary of the selected notes",
                    raw_utterance=raw_input,
                    parameters={"note_ids": note_ids},
                )
            ], ctx

        summarize = re.fullmatch(
            r"(?:please\s+)?summarize(?:\s+note)?\s+(.+)$",
            text,
            flags=re.IGNORECASE,
        )
        if summarize and self.notes_store is not None:
            query = summarize.group(1).strip()
            return [
                ActionProposal(
                    action_type="summarize_personal_note",
                    target_app="Notes",
                    summary=f"Summarize note '{query}'",
                    raw_utterance=raw_input,
                    parameters={"query": query},
                )
            ], ctx

        draft_event = re.fullmatch(
            r"(?:please\s+)?draft calendar entry\s+(.+?)\s+((?:today|tomorrow|\d{4}-\d{2}-\d{2}).+)$",
            text,
            flags=re.IGNORECASE,
        )
        if draft_event:
            title = draft_event.group(1).strip()
            when = draft_event.group(2).strip()
            return [
                ActionProposal(
                    action_type="draft_event",
                    target_app="Calendar",
                    summary=f"Draft calendar entry '{title}' at {when}",
                    raw_utterance=raw_input,
                    parameters={"title": title, "when": when},
                )
            ], ctx

        draft_message = re.fullmatch(
            r"(?:please\s+)?draft message to\s+(.+?)\s+saying\s+(.+)$",
            text,
            flags=re.IGNORECASE,
        )
        if draft_message:
            recipient = draft_message.group(1).strip()
            body = draft_message.group(2).strip()
            return [
                ActionProposal(
                    action_type="draft_message",
                    target_app="Messages",
                    recipient=recipient,
                    summary=f"Draft message to {recipient}",
                    raw_utterance=raw_input,
                    parameters={"recipient": recipient, "body": body},
                )
            ], ctx

        tutor = classify_tutor_request(text)
        if tutor:
            return [
                ActionProposal(
                    action_type="tutor_reply",
                    target_app="Tutor",
                    summary=f"Tutor {tutor['kind']}",
                    raw_utterance=raw_input,
                    parameters=tutor,
                )
            ], ctx

        if re.search(r"\b(deploy|publish the service|production release)\b", lower):
            return [
                ActionProposal(
                    action_type="assistant_plan",
                    target_app="Vayu",
                    summary="Unsupported command. Deployment is not available. No deployment connector is configured and nothing was deployed.",
                    raw_utterance=raw_input,
                    parameters={
                        "prompt": "Unsupported command. Deployment is not available. No deployment connector is configured and nothing was deployed."
                    },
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
