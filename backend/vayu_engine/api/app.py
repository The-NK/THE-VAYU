"""FastAPI server exposing Vayu's unified Android & Desktop orchestration API."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from vayu_engine.agent.orchestrator import AgentOrchestrator, TaskSession
from vayu_engine.audit.logger import AuditEntry, AuditLogger, AuditOutcome
from vayu_engine.config import VayuConfig
from vayu_engine.models.memory import (
    CredentialStorageForbiddenError,
    MemoryStore,
    Routine,
    RoutineStatus,
)
from vayu_engine.safety.policy_engine import PolicyEngine
from vayu_engine.sandbox.executor import SandboxExecutor
from vayu_engine.tools.registry import ToolRegistry
from vayu_engine.voice.pipeline import VoicePipeline


class CommandRequest(BaseModel):
    text: str | None = None
    voice_transcript_hint: str | None = None
    session_id: str = "default"
    device: str = Field(default="android", pattern="^(android|desktop)$")


class ConfirmTaskRequest(BaseModel):
    approved: bool
    device: str = Field(default="desktop", pattern="^(android|desktop)$")


class PreferenceRequest(BaseModel):
    key: str
    value: str
    is_sensitive: bool = False


class ContactRequest(BaseModel):
    name: str
    preferred_channel: str = "whatsapp"
    handle: str = ""
    relationship_notes: str = ""


class ProjectRequest(BaseModel):
    name: str
    status: str = "active"
    workspace_folder: str = ""
    summary: str = ""


class CreateRoutineRequest(BaseModel):
    name: str
    trigger: str
    command_template: str
    suggested_by_vayu: bool = False


class UpdateRoutineRequest(BaseModel):
    status: RoutineStatus


class UpdatePermissionRequest(BaseModel):
    granted: bool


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
    return VayuRuntime(
        config=cfg,
        policy=policy,
        memory=memory,
        audit=audit,
        sandbox=sandbox,
        tools=tools,
        voice=voice,
        orchestrator=orchestrator,
    )


def create_app(config: VayuConfig | None = None) -> FastAPI:
    runtime = build_runtime(config)

    app = FastAPI(
        title="Vayu Agent Engine",
        description="The unseen force that moves the world.",
        version="0.1.0",
    )
    app.state.vayu = runtime

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(runtime.config.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "agent": "vayu", "tagline": "The unseen force that moves the world."}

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

    @app.post("/commands", response_model=TaskSession)
    def submit_command(req: CommandRequest) -> TaskSession:
        audio_bytes = (
            req.voice_transcript_hint.encode("utf-8")
            if req.voice_transcript_hint is not None
            else None
        )
        return runtime.orchestrator.submit_command(
            text=req.text,
            audio_bytes=audio_bytes,
            session_id=req.session_id,
            device=req.device,
        )

    @app.post("/tasks/{task_id}/confirm", response_model=TaskSession)
    def confirm_task(task_id: str, req: ConfirmTaskRequest) -> TaskSession:
        try:
            return runtime.orchestrator.resolve_confirmation(
                task_id=task_id, approved=req.approved, device=req.device
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/tasks", response_model=list[TaskSession])
    def list_tasks() -> list[TaskSession]:
        return list(reversed(list(runtime.orchestrator.tasks.values())))

    @app.get("/tasks/{task_id}", response_model=TaskSession)
    def get_task(task_id: str) -> TaskSession:
        task = runtime.orchestrator.tasks.get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.get("/audit", response_model=list[AuditEntry])
    def list_audit(limit: int = 100) -> list[AuditEntry]:
        return runtime.audit.list_entries(limit=limit)

    @app.post("/audit/{entry_id}/reverse", response_model=AuditEntry)
    def reverse_audit_entry(entry_id: str) -> AuditEntry:
        try:
            return runtime.audit.reverse_action(entry_id)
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

    @app.post("/memory/preferences")
    def set_preference(req: PreferenceRequest) -> dict[str, Any]:
        try:
            return runtime.memory.set_preference(
                req.key, req.value, is_sensitive=req.is_sensitive
            ).model_dump()
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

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
