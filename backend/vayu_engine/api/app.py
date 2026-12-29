"""FastAPI server exposing Vayu's unified Android & Desktop orchestration API."""

from __future__ import annotations

import asyncio
import base64
import json
import struct
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from vayu_engine.agent.orchestrator import AgentMode, AgentOrchestrator, TaskSession
from vayu_engine.api.access import protect
from vayu_engine.audit.logger import AuditEntry, AuditLogger, AuditOutcome
from vayu_engine.config import VayuConfig
from vayu_engine.models.checkpoints import CheckpointError, StateCheckpointStore
from vayu_engine.models.memory import (
    CredentialStorageForbiddenError,
    MemoryStore,
    Routine,
    RoutineStatus,
    assert_no_credentials,
)
from vayu_engine.providers.router import ProviderRouter
from vayu_engine.providers.vault import OwnerCredentialVault, VaultConflictError, VaultError
from vayu_engine.research.search import ResearchEngine, ResearchSecurityError
from vayu_engine.safety.policy_engine import PolicyEngine
from vayu_engine.sandbox.executor import SandboxExecutor, SandboxViolationError
from vayu_engine.tools.code_inspector import inspect_scoped_project
from vayu_engine.tools.documents import analyze_document, generate_artifact
from vayu_engine.tools.registry import ToolRegistry
from vayu_engine.voice.pipeline import VoicePipeline


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_max_length=1500, str_min_length=1, str_strip_whitespace=True
    )


class CommandRequest(Input):
    text: str | None = None
    voice_transcript_hint: str | None = None
    session_id: str = Field(default="default", pattern="^[a-zA-Z0-9_-]{1,64}$")
    device: str = Field(default="android", pattern="^(android|desktop)$")
    mode: AgentMode = AgentMode.AGENT


class ConfirmTaskRequest(Input):
    approved: StrictBool
    device: str = Field(default="desktop", pattern="^(android|desktop)$")
    approval_id: str | None = Field(default=None, max_length=64)
    plan_version: int | None = Field(default=None, ge=1)
    approval_digest: str | None = Field(default=None, max_length=128)


class EditPlanRequest(Input):
    step_index: int = Field(default=0, ge=0, le=10)
    recipient: str | None = Field(default=None, max_length=120)
    summary: str | None = Field(default=None, max_length=300)
    parameters: dict[str, Any] | None = None
    device: str = Field(default="desktop", pattern="^(android|desktop)$")


class ExecutePlanRequest(Input):
    device: str = Field(default="desktop", pattern="^(android|desktop)$")


class ProviderCheckRequest(Input):
    provider: str | None = Field(default=None, max_length=64)
    simulated_status: int | None = Field(default=None, ge=100, le=599)
    retry_after: int | None = Field(default=None, ge=1, le=86400)
    quota_exhausted: StrictBool = False


class ReminderRequest(Input):
    title: str = Field(min_length=1, max_length=200)
    due_at: str = Field(min_length=10, max_length=64)
    timezone: str = Field(default="UTC", min_length=1, max_length=64)
    private: StrictBool = True
    idempotency_key: str | None = Field(default=None, max_length=100)


class ReminderPatchRequest(Input):
    title: str | None = Field(default=None, max_length=200)
    due_at: str | None = Field(default=None, max_length=64)
    timezone: str | None = Field(default=None, max_length=64)
    status: str | None = Field(default=None, pattern="^(scheduled|completed|cancelled|failed)$")
    private: StrictBool | None = None


class MemorySettingsRequest(Input):
    enabled: StrictBool


class AudioValidateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content_type: str = Field(default="audio/wav", max_length=64)
    audio_base64: str = Field(min_length=1, max_length=12000)


class PreferenceRequest(Input):
    key: str
    value: str
    is_sensitive: bool = False


class ContactRequest(Input):
    name: str
    preferred_channel: str = "whatsapp"
    handle: str = ""
    relationship_notes: str = ""


class ProjectRequest(Input):
    name: str
    status: str = "active"
    workspace_folder: str = ""
    summary: str = ""


class CreateRoutineRequest(Input):
    name: str
    trigger: str
    command_template: str
    suggested_by_vayu: bool = False


class UpdateRoutineRequest(Input):
    status: RoutineStatus


class UpdatePermissionRequest(Input):
    granted: StrictBool


class AddCredentialRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = Field(min_length=1, max_length=40)
    label: str = Field(min_length=1, max_length=80)
    secret_value: str = Field(min_length=12, max_length=512)
    project_group: str = Field(default="default", max_length=64)
    quota_identity: str = Field(default="unknown", max_length=64)
    models: list[str] = Field(default_factory=list, max_length=20)


class RotateCredentialRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    new_secret_value: str = Field(min_length=12, max_length=512)
    expected_version: int = Field(ge=1)
    overlap_seconds: int = Field(default=0, ge=0, le=86400)
    label: str | None = Field(default=None, max_length=80)


class CredentialStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern="^(enabled|disabled|revoked)$")
    expected_version: int | None = Field(default=None, ge=1)


class CredentialTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    simulated_status: int | None = Field(default=None, ge=100, le=599)


class CatalogToggleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool


class BudgetUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    monthly_limit_usd: float | None = Field(default=None, ge=0, le=100000)
    per_task_limit_usd: float | None = Field(default=None, ge=0, le=1000)
    alert_threshold_pct: int | None = Field(default=None, ge=1, le=100)
    hard_stop: StrictBool | None = None


class ResearchQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=300)
    domain_filter: str = Field(default="", max_length=120)
    freshness_days: int | None = Field(default=None, ge=1, le=3650)
    limit: int = Field(default=4, ge=1, le=8)
    test_fixture: str | None = Field(default=None, max_length=40)
    target_url: str | None = Field(default=None, max_length=500)
    proposed_answer: str | None = Field(default=None, max_length=1000)


class AnalyzeDocumentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(min_length=1, max_length=120)
    content: str = Field(default="", max_length=12000)


class GenerateArtifactRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    relative_path: str = Field(min_length=1, max_length=160)
    title: str = Field(default="Vayu Artifact", max_length=120)
    content: str = Field(default="", max_length=12000)
    format: str = Field(default="md", pattern="^(md|txt|json|csv)$")


class CodeInspectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_name: str = Field(min_length=1, max_length=48)
    action: str = Field(default="list", max_length=24)
    relative_file: str | None = Field(default=None, max_length=160)
    proposed_patch: str | None = Field(default=None, max_length=8000)


@dataclass
class VayuRuntime:
    config: VayuConfig
    policy: PolicyEngine
    memory: MemoryStore
    audit: AuditLogger
    sandbox: SandboxExecutor
    tools: ToolRegistry
    voice: VoicePipeline
    orchestrator: AgentOrchestrator
    checkpoints: StateCheckpointStore
    providers: ProviderRouter
    vault: OwnerCredentialVault
    research: ResearchEngine


def build_runtime(config: VayuConfig | None = None) -> VayuRuntime:
    cfg = config or VayuConfig.from_env()
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    policy = PolicyEngine(batch_confirmation_threshold=cfg.batch_confirmation_threshold)
    memory = MemoryStore(cfg.memory_db_path, encryption_key=cfg.encryption_key)
    audit = AuditLogger(cfg.audit_log_path)
    sandbox = SandboxExecutor(
        workspace_dir=cfg.sandbox_workspace_dir,
        trash_dir=cfg.sandbox_trash_dir,
        allowed_hosts=cfg.allowed_hosts,
    )
    tools = ToolRegistry(sandbox=sandbox, memory=memory)
    voice = VoicePipeline(latency_budget_ms=cfg.voice_latency_budget_ms)
    orchestrator = AgentOrchestrator(
        policy=policy,
        memory=memory,
        audit=audit,
        tools=tools,
        voice=voice,
    )
    checkpoints = StateCheckpointStore(cfg.data_dir / "state_checkpoint.enc", memory._fernet)
    providers = ProviderRouter(
        active_provider=cfg.llm_provider,
        active_model=cfg.llm_model,
        api_key_configured=bool(cfg.llm_api_key),
    )
    vault = OwnerCredentialVault(cfg.data_dir / "owner_credentials.enc", memory._fernet)
    vault.discover_env_credentials(actor_role="owner")
    providers.sync_configured_from_vault(vault)
    research = ResearchEngine()
    return VayuRuntime(
        config=cfg,
        policy=policy,
        memory=memory,
        audit=audit,
        sandbox=sandbox,
        tools=tools,
        voice=voice,
        orchestrator=orchestrator,
        checkpoints=checkpoints,
        providers=providers,
        vault=vault,
        research=research,
    )


def create_app(config: VayuConfig | None = None) -> FastAPI:
    runtime = build_runtime(config)

    app = FastAPI(
        title="Vayu Agent Engine",
        description="The unseen force that moves the world.",
        version="0.3.0",
    )
    app.state.vayu = runtime

    protect(app, runtime.config)
    seen: dict[str, str | None] = {}
    reminders: dict[str, dict[str, Any]] = {}
    event_log: deque[dict[str, Any]] = deque(maxlen=200)
    event_seq = 0
    ws_subscribers: list[tuple[asyncio.Queue, str]] = []

    # Load durable checkpoint safely without overwriting valid files on error
    checkpoint_ok = True
    try:
        loaded = runtime.checkpoints.load()
        for tid, raw_task in loaded["tasks"].items():
            try:
                runtime.orchestrator.tasks[tid] = TaskSession.model_validate(raw_task)
            except ValueError:
                continue
        seen.update(loaded["idempotency"])
        runtime.tools.calendar_events.update(loaded["calendar_events"])
        reminders.update(loaded["reminders"])
        runtime.orchestrator.session_context.update(loaded["session_context"])
    except CheckpointError:
        checkpoint_ok = False

    def persist_state() -> None:
        runtime.checkpoints.save(
            tasks={k: v.model_dump(mode="json") for k, v in list(runtime.orchestrator.tasks.items())[-200:]},
            idempotency=seen,
            calendar_events=runtime.tools.calendar_events,
            reminders=reminders,
            session_context=runtime.orchestrator.session_context,
        )

    def emit_event(event_type: str, task_id: str, account_id: str, payload: dict[str, Any]) -> None:
        nonlocal event_seq
        event_seq += 1
        evt = {
            "version": "1.0",
            "seq": event_seq,
            "type": event_type,
            "task_id": task_id,
            "account_id": account_id,
            "timestamp": datetime.now(UTC).isoformat(),
            "payload": payload,
        }
        event_log.append(evt)
        for q, sub_acct in ws_subscribers:
            if sub_acct == account_id:
                try:
                    q.put_nowait(evt)
                except asyncio.QueueFull:
                    pass

    def req_account(request: Request) -> str:
        return getattr(request.state, "account_id", "owner")

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "invalid_input"}, 422)

    @app.delete("/tasks")
    def clear(request: Request):
        acct = req_account(request)
        if acct == "owner":
            runtime.orchestrator.tasks.clear()
            runtime.orchestrator.session_context.clear()
        else:
            for tid in [k for k, t in runtime.orchestrator.tasks.items() if t.account_id == acct]:
                del runtime.orchestrator.tasks[tid]
        persist_state()
        return {"cleared": True}

    @app.delete("/memory/{collection}/{key}")
    def forget(collection: str, key: str):
        fn = {
            "preferences": runtime.memory.delete_preference,
            "contacts": runtime.memory.delete_contact,
            "projects": runtime.memory.delete_project,
        }.get(collection)
        if not fn or not fn(key):
            raise HTTPException(404, "unknown_record")
        return {"deleted": True}

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(runtime.config.cors_origins),
        allow_methods=["POST", "GET", "DELETE", "PATCH", "PUT"],
        expose_headers=["Server-Timing"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "agent": "vayu",
            "version": "0.3.0",
            "tagline": "The unseen force that moves the world.",
        }

    @app.get("/ready")
    def ready() -> dict[str, Any]:
        return {
            "status": "ready" if checkpoint_ok else "degraded",
            "checkpoint_ok": checkpoint_ok,
        }

    @app.get("/capabilities")
    def capabilities() -> dict[str, Any]:
        return {
            "modes": [
                {"id": "ask", "label": "Ask", "status": "available", "side_effects": "read_only"},
                {"id": "plan", "label": "Plan", "status": "available", "side_effects": "proposal_only"},
                {"id": "agent", "label": "Agent", "status": "available", "side_effects": "policy_gated"},
                {"id": "research", "label": "Research", "status": "available", "side_effects": "read_only_grounded"},
            ],
            "tools": [
                {"id": "files.sandbox", "label": "Sandbox notes & files", "status": "permission_required", "granted": runtime.memory.permissions["files.sandbox"].granted},
                {"id": "calendar.events", "label": "Calendar & reminders", "status": "permission_required", "granted": runtime.memory.permissions["calendar.events"].granted},
                {"id": "voice.microphone", "label": "Microphone & voice", "status": "permission_required", "granted": runtime.memory.permissions["voice.microphone"].granted},
                {"id": "browser.research", "label": "Allowlisted browser links", "status": "permission_required", "granted": runtime.memory.permissions["browser.research"].granted},
                {"id": "apps.messaging", "label": "Outbound messaging", "status": "unavailable", "reason": "No messaging provider connected. Preview only."},
                {"id": "native.launch", "label": "Local OS app launch", "status": "unavailable", "reason": "Requires paired native companion."},
            ],
            "hard_blocks": [
                "financial_and_banking",
                "password_managers",
                "authenticator_2fa",
                "system_security_settings",
                "unapproved_installs",
            ],
        }

    @app.get("/models")
    def list_models() -> list[dict[str, Any]]:
        """User-safe list of enabled, configured models with zero admin metadata."""
        return runtime.providers.user_visible_catalog()

    # -----------------------------------------------------------------------
    # Owner-only AI Credential Vault, Catalog, Quota & Spend Oversight
    # -----------------------------------------------------------------------
    @app.get("/owner/credentials")
    def owner_list_credentials(
        request: Request,
        q: str = Query("", max_length=120),
        provider: str = Query("", max_length=40),
        status: str = Query("", max_length=24),
        offset: int = Query(0, ge=0),
        limit: int = Query(50, ge=1, le=200),
    ) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=False)
        return runtime.vault.list_metadata(
            actor_role=info["role"],
            query=q,
            provider=provider,
            status=status,
            offset=offset,
            limit=limit,
        )

    @app.get("/owner/credentials/backup")
    def owner_backup_credentials(request: Request) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=True)
        return runtime.vault.export_metadata_backup(actor_role=info["role"])

    @app.post("/owner/credentials/restore")
    def owner_restore_credentials(backup: dict[str, Any], request: Request) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=True)
        try:
            res = runtime.vault.restore_metadata_backup(
                backup, actor_role=info["role"], actor_principal=info["principal_id"]
            )
            runtime.providers.sync_configured_from_vault(runtime.vault)
            return res
        except VaultError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/owner/credentials")
    def owner_add_credential(req: AddCredentialRequest, request: Request) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=True)
        try:
            item = runtime.vault.add_credential(
                actor_role=info["role"],
                actor_principal=info["principal_id"],
                provider=req.provider,
                label=req.label,
                secret_value=req.secret_value,
                project_group=req.project_group,
                quota_identity=req.quota_identity,
                models=req.models,
            )
            runtime.providers.sync_configured_from_vault(runtime.vault)
            return item
        except VaultConflictError as exc:
            raise HTTPException(409, str(exc)) from exc
        except VaultError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.put("/owner/credentials/{credential_id}")
    def owner_rotate_credential(
        credential_id: str, req: RotateCredentialRequest, request: Request
    ) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=True)
        try:
            item = runtime.vault.rotate_credential(
                credential_id,
                actor_role=info["role"],
                actor_principal=info["principal_id"],
                new_secret_value=req.new_secret_value,
                expected_version=req.expected_version,
                overlap_seconds=req.overlap_seconds,
                label=req.label,
            )
            runtime.providers.sync_configured_from_vault(runtime.vault)
            return item
        except KeyError as exc:
            raise HTTPException(404, "credential_not_found") from exc
        except VaultConflictError as exc:
            raise HTTPException(409, str(exc)) from exc
        except VaultError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.patch("/owner/credentials/{credential_id}/status")
    def owner_update_credential_status(
        credential_id: str, req: CredentialStatusRequest, request: Request
    ) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=True)
        try:
            item = runtime.vault.set_status(
                credential_id,
                actor_role=info["role"],
                actor_principal=info["principal_id"],
                status=req.status,
                expected_version=req.expected_version,
            )
            runtime.providers.sync_configured_from_vault(runtime.vault)
            return item
        except KeyError as exc:
            raise HTTPException(404, "credential_not_found") from exc
        except VaultConflictError as exc:
            raise HTTPException(409, str(exc)) from exc
        except VaultError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/owner/credentials/{credential_id}/impact")
    def owner_credential_impact(credential_id: str, request: Request) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=False)
        try:
            return runtime.vault.impact_preview(credential_id, actor_role=info["role"])
        except KeyError as exc:
            raise HTTPException(404, "credential_not_found") from exc

    @app.delete("/owner/credentials/{credential_id}")
    def owner_delete_credential(credential_id: str, request: Request) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=True)
        try:
            res = runtime.vault.delete_credential(
                credential_id,
                actor_role=info["role"],
                actor_principal=info["principal_id"],
            )
            runtime.providers.sync_configured_from_vault(runtime.vault)
            return res
        except KeyError as exc:
            raise HTTPException(404, "credential_not_found") from exc

    @app.post("/owner/credentials/{credential_id}/test")
    def owner_test_credential(
        credential_id: str, req: CredentialTestRequest, request: Request
    ) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=False)
        try:
            return runtime.vault.test_credential(
                credential_id,
                actor_role=info["role"],
                actor_principal=info["principal_id"],
                simulated_status=req.simulated_status,
            )
        except KeyError as exc:
            raise HTTPException(404, "credential_not_found") from exc

    @app.get("/owner/catalog")
    def owner_get_catalog(request: Request) -> list[dict[str, Any]]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return runtime.providers.owner_catalog()

    @app.patch("/owner/catalog/{model_id}")
    def owner_toggle_catalog_model(
        model_id: str, req: CatalogToggleRequest, request: Request
    ) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.set_model_enabled(model_id, req.enabled)
        except KeyError as exc:
            raise HTTPException(404, "model_not_found") from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.get("/owner/usage")
    def owner_usage(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return runtime.providers.usage_summary()

    @app.patch("/owner/budget")
    def owner_update_budget(req: BudgetUpdateRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.update_budget(
                monthly_limit_usd=req.monthly_limit_usd,
                per_task_limit_usd=req.per_task_limit_usd,
                alert_threshold_pct=req.alert_threshold_pct,
                hard_stop=req.hard_stop,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/owner/audit")
    def owner_audit(request: Request, limit: int = Query(100, ge=1, le=500)) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=False)
        return {
            "vault_events": runtime.vault.admin_audit(actor_role=info["role"], limit=limit),
            "auth_failures": list(app.state.auth_failures)[-50:],
        }

    # -----------------------------------------------------------------------
    # Grounded Live Research, Document Analysis, Verified Artifacts & Code
    # -----------------------------------------------------------------------
    @app.post("/research/query")
    def research_query(req: ResearchQueryRequest, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            return runtime.research.query(
                account_id=acct,
                query=req.query,
                domain_filter=req.domain_filter,
                freshness_days=req.freshness_days,
                limit=req.limit,
                test_fixture=req.test_fixture,
                target_url=req.target_url,
                proposed_answer=req.proposed_answer,
            )
        except ResearchSecurityError as exc:
            raise HTTPException(403, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/research/{research_id}")
    def get_research(research_id: str, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            return runtime.research.get(research_id, account_id=acct)
        except KeyError as exc:
            raise HTTPException(404, "research_not_found") from exc
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc

    @app.post("/research/{research_id}/cancel")
    def cancel_research(research_id: str, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            return runtime.research.cancel(research_id, account_id=acct)
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc

    @app.post("/artifacts/analyze")
    def api_analyze_document(req: AnalyzeDocumentRequest) -> dict[str, Any]:
        try:
            return analyze_document(req.filename, req.content)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/artifacts/generate")
    def api_generate_artifact(req: GenerateArtifactRequest) -> dict[str, Any]:
        try:
            return generate_artifact(
                runtime.sandbox,
                relative_path=req.relative_path,
                title=req.title,
                content=req.content,
                fmt=req.format,
            )
        except SandboxViolationError as exc:
            raise HTTPException(403, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/code/inspect")
    def api_inspect_code(req: CodeInspectRequest) -> dict[str, Any]:
        try:
            return inspect_scoped_project(
                runtime.sandbox,
                project_name=req.project_name,
                action=req.action,
                relative_file=req.relative_file,
                proposed_patch=req.proposed_patch,
            )
        except (SandboxViolationError, PermissionError) as exc:
            raise HTTPException(403, str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/diagnostics")
    def diagnostics(request: Request) -> dict[str, Any]:
        acct = req_account(request)
        acct_tasks = [t for t in runtime.orchestrator.tasks.values() if t.account_id == acct]
        return {
            "version": "0.3.0",
            "environment": runtime.config.env,
            "request_id": getattr(request.state, "request_id", ""),
            "checkpoint_ok": checkpoint_ok,
            "memory_enabled": runtime.memory.memory_enabled,
            "task_count": len(acct_tasks),
            "reminder_count": sum(1 for r in reminders.values() if r["account_id"] == acct),
            "calendar_event_count": len(runtime.tools.calendar_events),
            "provider": runtime.providers.status_snapshot(),
            "paired_device_count": sum(
                1 for d in app.state.devices.values() if d["account_id"] == acct and not d["revoked"]
            ),
            "secrets_exposed": False,
        }

    @app.get("/providers/status")
    def providers_status() -> dict[str, Any]:
        return runtime.providers.status_snapshot()

    @app.post("/providers/check")
    def providers_check(req: ProviderCheckRequest) -> dict[str, Any]:
        res = runtime.providers.check_connection(
            provider=req.provider,
            simulated_status=req.simulated_status,
            retry_after=req.retry_after,
            quota_exhausted=req.quota_exhausted,
        )
        return {
            "provider": res.provider,
            "model": res.model,
            "ok": res.ok,
            "status": res.status,
            "error_kind": res.error_kind.value,
            "message": res.message,
            "latency_ms": res.latency_ms,
            "retry_after_seconds": res.retry_after_seconds,
            "attempts": res.attempts,
        }

    @app.post("/voice/validate")
    def validate_audio(req: AudioValidateRequest) -> dict[str, Any]:
        if req.content_type.lower() not in {"audio/wav", "audio/x-wav", "audio/pcm", "audio/webm"}:
            raise HTTPException(422, "invalid_audio_format")
        try:
            raw = base64.b64decode(req.audio_base64, validate=True)
        except Exception as exc:
            raise HTTPException(422, "invalid_audio_encoding") from exc
        if len(raw) < 44 or raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
            raise HTTPException(422, "invalid_audio_format")
        channels, sample_rate = struct.unpack("<HI", raw[22:28])
        if channels not in (1, 2) or sample_rate not in (8000, 16000, 22050, 24000, 44100, 48000):
            raise HTTPException(422, "unsupported_audio_parameters")
        return {
            "valid": True,
            "channels": channels,
            "sample_rate": sample_rate,
            "byte_length": len(raw),
            "stored": False,
        }

    @app.get("/reminders")
    def list_reminders(request: Request) -> list[dict[str, Any]]:
        acct = req_account(request)
        return sorted(
            [r for r in reminders.values() if r["account_id"] == acct],
            key=lambda r: r["due_at_utc"],
        )

    @app.post("/reminders")
    def create_reminder(req: ReminderRequest, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            assert_no_credentials(req.title)
        except CredentialStorageForbiddenError:
            raise HTTPException(422, "sensitive_input") from None
        try:
            parsed_dt = datetime.fromisoformat(req.due_at)
            if parsed_dt.tzinfo is None:
                from zoneinfo import ZoneInfo

                parsed_dt = parsed_dt.replace(tzinfo=ZoneInfo(req.timezone))
            due_utc = parsed_dt.astimezone(UTC).isoformat()
        except Exception as exc:
            raise HTTPException(422, "invalid_datetime_or_timezone") from exc
        if req.idempotency_key:
            existing = next(
                (
                    r
                    for r in reminders.values()
                    if r["account_id"] == acct and r.get("idempotency_key") == req.idempotency_key
                ),
                None,
            )
            if existing:
                return existing
        rid = f"rem_{uuid.uuid4().hex[:10]}"
        item = {
            "reminder_id": rid,
            "account_id": acct,
            "title": req.title.strip(),
            "due_at_input": req.due_at,
            "due_at_utc": due_utc,
            "timezone": req.timezone,
            "private": req.private,
            "status": "scheduled",
            "idempotency_key": req.idempotency_key,
            "created_at": datetime.now(UTC).isoformat(),
            "delivery": "durable_in_app",
        }
        reminders[rid] = item
        persist_state()
        return item

    @app.patch("/reminders/{reminder_id}")
    def update_reminder(
        reminder_id: str, req: ReminderPatchRequest, request: Request
    ) -> dict[str, Any]:
        acct = req_account(request)
        item = reminders.get(reminder_id)
        if not item or item["account_id"] != acct:
            raise HTTPException(404, "reminder_not_found")
        if req.title is not None:
            item["title"] = req.title.strip()
        if req.due_at is not None:
            tz_name = req.timezone or item["timezone"]
            try:
                dt = datetime.fromisoformat(req.due_at)
                if dt.tzinfo is None:
                    from zoneinfo import ZoneInfo

                    dt = dt.replace(tzinfo=ZoneInfo(tz_name))
                item["due_at_input"] = req.due_at
                item["due_at_utc"] = dt.astimezone(UTC).isoformat()
                item["timezone"] = tz_name
            except Exception as exc:
                raise HTTPException(422, "invalid_datetime_or_timezone") from exc
        if req.status is not None:
            item["status"] = req.status
        if req.private is not None:
            item["private"] = req.private
        persist_state()
        return item

    @app.delete("/reminders/{reminder_id}")
    def delete_reminder(reminder_id: str, request: Request) -> dict[str, bool]:
        acct = req_account(request)
        item = reminders.get(reminder_id)
        if not item or item["account_id"] != acct:
            raise HTTPException(404, "reminder_not_found")
        del reminders[reminder_id]
        persist_state()
        return {"deleted": True}

    @app.websocket("/ws/tasks")
    async def ws_tasks(ws: WebSocket):
        origin = ws.headers.get("origin")
        if origin and origin not in app.state.origins:
            await ws.close(code=4403, reason="origin_denied")
            return
        token = ws.query_params.get("token") or ""
        auth_header = ws.headers.get("authorization") or (f"Bearer {token}" if token else "")
        info = app.state.session_info(auth_header)
        if not info:
            await ws.close(code=4401, reason="pairing_required")
            return
        await ws.accept()
        acct = info["account_id"]
        last_seq_raw = ws.query_params.get("last_seq", "0")
        last_seq = int(last_seq_raw) if last_seq_raw.isdigit() else 0
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        ws_subscribers.append((q, acct))
        try:
            # Replay missed events after cursor for this account only
            for evt in list(event_log):
                if evt["account_id"] == acct and evt["seq"] > last_seq:
                    await ws.send_json(evt)
            while True:
                try:
                    evt = await asyncio.wait_for(q.get(), timeout=20.0)
                    await ws.send_json(evt)
                except TimeoutError:
                    await ws.send_json({"version": "1.0", "type": "ping", "seq": event_seq})
        except WebSocketDisconnect:
            pass
        finally:
            if (q, acct) in ws_subscribers:
                ws_subscribers.remove((q, acct))

    @app.get("/security/status")
    def security_status() -> dict[str, Any]:
        entries = runtime.audit.list_entries(limit=500)
        blocked_count = sum(1 for e in entries if e.outcome == AuditOutcome.BLOCKED)
        granted_perms = sum(1 for p in runtime.memory.permissions.values() if p.granted)
        return {
            "sandbox_active": True,
            "hard_blocks_enforced": [
                "financial_and_banking",
                "password_managers",
                "authenticator_2fa",
                "system_security_settings",
                "unapproved_installs",
            ],
            "memory_encrypted_at_rest": True,
            "credential_storage_forbidden": True,
            "granted_permissions": granted_perms,
            "total_permissions": len(runtime.memory.permissions),
            "blocked_attempts_logged": blocked_count,
            "allowed_research_hosts": list(runtime.config.allowed_hosts),
        }

    @app.post("/commands/stream")
    async def stream(req: CommandRequest, request: Request):
        loop = asyncio.get_running_loop()
        queue = asyncio.Queue()
        cancel = threading.Event()

        def progress(message):
            loop.call_soon_threadsafe(queue.put_nowait, {"phase": message})
            return not cancel.is_set()

        async def produce():
            async with app.state.lock:
                start = time.perf_counter()
                try:
                    if not app.state.valid(request.headers.get("authorization")):
                        raise HTTPException(401, "session_expired")
                    if cancel.is_set():
                        return
                    task = await asyncio.to_thread(run, req, request, progress)
                    dur = round((time.perf_counter() - start) * 1000, 2)
                    runtime.providers.record_latency("deterministic_local", "vayu-local-rules-v1", dur)
                    queue.put_nowait(
                        {
                            "task": task.model_dump(mode="json"),
                            "engine": dur,
                        }
                    )
                except HTTPException as exc:
                    queue.put_nowait({"error": exc.detail})
                except (OSError, ValueError, RuntimeError):
                    queue.put_nowait({"error": "Check history before retrying."})
                finally:
                    queue.put_nowait(None)

        async def events():
            worker = asyncio.create_task(produce())
            try:
                while (item := await queue.get()) is not None:
                    yield json.dumps(item) + "\n"
            finally:
                cancel.set()
                await asyncio.shield(worker)

        return StreamingResponse(
            events(), media_type="application/x-ndjson", headers={"X-Accel-Buffering": "no"}
        )

    @app.post("/commands", response_model=TaskSession)
    def submit_command(req: CommandRequest, request: Request) -> TaskSession:
        return run(req, request)

    def run(req: CommandRequest, request: Request, progress=None):
        acct = req_account(request)
        if bool(req.text) == bool(req.voice_transcript_hint):
            raise HTTPException(422, "one_command_required")
        text = req.text or req.voice_transcript_hint
        try:
            assert_no_credentials(text)
        except CredentialStorageForbiddenError:
            raise HTTPException(422, "sensitive_input") from None
        key = request.headers.get("idempotency-key")
        agent = runtime.orchestrator
        if key and len(key) > 100:
            raise HTTPException(422, "invalid_key")
        scoped_key = f"{acct}:{key}" if key else None
        if scoped_key and scoped_key in seen:
            task = agent.tasks.get(seen[scoped_key] or "")
            if not task or (text, req.session_id, req.device) != (
                task.raw_input,
                task.session_id,
                task.origin_device,
            ):
                raise HTTPException(409, "key_reused")
            return task
        if len(agent.tasks) >= 200:
            raise HTTPException(409, "clear_history")
        if scoped_key:
            if len(seen) >= 1024:
                del seen[next(iter(seen))]
            seen[scoped_key] = None
        task = agent.submit_command(
            text=text,
            session_id=req.session_id,
            device=req.device,
            mode=req.mode,
            account_id=acct,
            progress=progress,
        )
        if scoped_key:
            seen[scoped_key] = task.task_id
        persist_state()
        emit_event(
            "task.updated",
            task.task_id,
            acct,
            {"status": task.status.value, "mode": task.mode.value, "plan_version": task.plan_version},
        )
        return task

    @app.post("/tasks/{task_id}/confirm", response_model=TaskSession)
    def confirm_task(task_id: str, req: ConfirmTaskRequest, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing and existing.account_id != acct:
            raise HTTPException(status_code=403, detail="forbidden")
        try:
            task = runtime.orchestrator.resolve_confirmation(
                task_id=task_id,
                approved=req.approved,
                device=req.device,
                approval_id=req.approval_id,
                plan_version=req.plan_version,
                approval_digest=req.approval_digest,
            )
            persist_state()
            emit_event("task.updated", task.task_id, acct, {"status": task.status.value})
            return task
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/tasks/{task_id}/plan", response_model=TaskSession)
    def edit_task_plan(task_id: str, req: EditPlanRequest, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing and existing.account_id != acct:
            raise HTTPException(status_code=403, detail="forbidden")
        try:
            task = runtime.orchestrator.edit_plan(
                task_id=task_id,
                step_index=req.step_index,
                recipient=req.recipient,
                summary=req.summary,
                parameters=req.parameters,
                device=req.device,
            )
            persist_state()
            emit_event(
                "task.plan_updated",
                task.task_id,
                acct,
                {"status": task.status.value, "plan_version": task.plan_version},
            )
            return task
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, IndexError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/tasks/{task_id}/execute", response_model=TaskSession)
    def execute_task_plan(task_id: str, req: ExecutePlanRequest, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing and existing.account_id != acct:
            raise HTTPException(status_code=403, detail="forbidden")
        try:
            task = runtime.orchestrator.execute_plan(task_id=task_id, device=req.device)
            persist_state()
            emit_event("task.updated", task.task_id, acct, {"status": task.status.value})
            return task
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/tasks/{task_id}/cancel", response_model=TaskSession)
    def cancel_task_route(task_id: str, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing and existing.account_id != acct:
            raise HTTPException(status_code=403, detail="forbidden")
        try:
            task = runtime.orchestrator.cancel_task(task_id=task_id)
            persist_state()
            emit_event("task.updated", task.task_id, acct, {"status": task.status.value})
            return task
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/tasks/{task_id}/verify", response_model=TaskSession)
    def verify_task_route(task_id: str, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing and existing.account_id != acct:
            raise HTTPException(status_code=403, detail="forbidden")
        try:
            task = runtime.orchestrator.verify_task(task_id=task_id)
            persist_state()
            return task
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/tasks", response_model=list[TaskSession])
    def list_tasks(request: Request, q: str = Query("", max_length=120)) -> list[TaskSession]:
        acct = req_account(request)
        items = [t for t in runtime.orchestrator.tasks.values() if t.account_id == acct]
        if q.strip():
            needle = q.strip().lower()
            items = [
                t
                for t in items
                if needle in t.normalized_input.lower() or needle in t.summary.lower()
            ]
        return list(reversed(items))

    @app.get("/tasks/{task_id}", response_model=TaskSession)
    def get_task(task_id: str, request: Request) -> TaskSession:
        acct = req_account(request)
        task = runtime.orchestrator.tasks.get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        if task.account_id != acct:
            raise HTTPException(status_code=403, detail="forbidden")
        return task

    @app.get("/audit", response_model=list[AuditEntry])
    def list_audit(limit: int = Query(100, ge=1, le=200)) -> list[AuditEntry]:
        return runtime.audit.list_entries(limit=limit)

    @app.post("/audit/{entry_id}/reverse", response_model=AuditEntry)
    def reverse_audit_entry(entry_id: str) -> AuditEntry:
        try:
            target = next(
                (e for e in runtime.audit.list_entries(1000) if e.entry_id == entry_id), None
            )
            if target:
                scope = {
                    "create_note": "files.sandbox",
                    "delete_file": "files.sandbox",
                    "organize_files": "files.sandbox",
                    "create_event": "calendar.events",
                    "delete_event": "calendar.events",
                }.get(target.action_type)
                if not scope or not runtime.memory.permissions[scope].granted:
                    raise HTTPException(403, "permission_required")
            result = runtime.audit.reverse_action(entry_id)
            for task in runtime.orchestrator.tasks.values():
                if entry_id in task.reversible_entry_ids:
                    task.reversible_entry_ids.remove(entry_id)
            persist_state()
            return result
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/memory")
    def get_memory() -> dict[str, Any]:
        return runtime.memory.export_all()

    @app.get("/memory/export")
    def export_memory() -> dict[str, Any]:
        return runtime.memory.export_all()

    @app.patch("/memory/settings")
    def update_memory_settings(req: MemorySettingsRequest) -> dict[str, bool]:
        enabled = runtime.memory.set_memory_enabled(req.enabled)
        return {"memory_enabled": enabled}

    @app.post("/memory/preferences")
    def set_preference(req: PreferenceRequest) -> dict[str, Any]:
        try:
            return runtime.memory.set_preference(
                req.key, req.value, is_sensitive=req.is_sensitive
            ).model_dump()
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.post("/memory/contacts")
    def upsert_contact(req: ContactRequest) -> dict[str, Any]:
        try:
            return runtime.memory.upsert_contact(
                name=req.name,
                preferred_channel=req.preferred_channel,
                handle=req.handle,
                relationship_notes=req.relationship_notes,
            ).model_dump()
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.post("/memory/projects")
    def upsert_project(req: ProjectRequest) -> dict[str, Any]:
        try:
            return runtime.memory.upsert_project(
                name=req.name,
                status=req.status,
                workspace_folder=req.workspace_folder,
                summary=req.summary,
            ).model_dump()
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/memory")
    def wipe_memory() -> dict[str, str]:
        runtime.memory.delete_all_memory()
        return {"status": "wiped"}

    @app.get("/routines", response_model=list[Routine])
    def list_routines() -> list[Routine]:
        return list(runtime.memory.routines.values())

    @app.post("/routines", response_model=Routine)
    def create_routine(req: CreateRoutineRequest) -> Routine:
        try:
            return runtime.memory.create_routine(
                name=req.name,
                trigger=req.trigger,
                command_template=req.command_template,
                suggested_by_vayu=req.suggested_by_vayu,
            )
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/routines/{routine_id}", response_model=Routine)
    def update_routine(routine_id: str, req: UpdateRoutineRequest) -> Routine:
        try:
            return runtime.memory.update_routine_status(routine_id, req.status)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.delete("/routines/{routine_id}")
    def delete_routine(routine_id: str) -> dict[str, bool]:
        return {"deleted": runtime.memory.delete_routine(routine_id)}

    @app.get("/permissions")
    def list_permissions() -> list[dict[str, Any]]:
        return [p.model_dump() for p in runtime.memory.permissions.values()]

    @app.patch("/permissions/{permission_id}")
    def update_permission(permission_id: str, req: UpdatePermissionRequest) -> dict[str, Any]:
        try:
            return runtime.memory.set_permission(permission_id, req.granted).model_dump()
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return app


app = create_app()
