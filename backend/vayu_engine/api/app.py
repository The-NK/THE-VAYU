"""FastAPI server exposing Vayu's unified Android & Desktop orchestration API."""

from __future__ import annotations

import asyncio
import base64
import contextlib
import hashlib
import json
import os
import re
import sqlite3
import struct
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from cryptography.fernet import InvalidToken
from fastapi import Depends, FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from vayu_engine.agent.orchestrator import (
    VAULT_CHAT_PATTERN,
    AcknowledgementWithheld,
    AgentMode,
    AgentOrchestrator,
    TaskSession,
)
from vayu_engine.api.access import compatible_client, protect
from vayu_engine.api.workload import BackoffGate, BoundedTaskQueue, directory_bytes
from vayu_engine.audit.logger import AuditEntry, AuditLogger, AuditOutcome, redact_text
from vayu_engine.config import VayuConfig
from vayu_engine.desktop.broker import DesktopJob
from vayu_engine.desktop.layout import CHECK, LOOK, UNPLACE, Seen
from vayu_engine.intent.dry_adapter import DryIntentError, classify
from vayu_engine.models.checkpoints import CheckpointError, StateCheckpointStore
from vayu_engine.models.draft_store import DraftStore
from vayu_engine.models.incident_store import IncidentStore, IncidentStoreError
from vayu_engine.models.memory import (
    CredentialStorageForbiddenError,
    MemoryStore,
    Routine,
    RoutineStatus,
    assert_no_credentials,
)
from vayu_engine.models.sqlite_store import SQLiteDurableStore, SQLiteIntegrityError
from vayu_engine.models.workflow_store import WorkflowStore, WorkflowStoreError
from vayu_engine.providers.nvidia import inventory as nvidia_inventory
from vayu_engine.providers.router import ProviderRouter
from vayu_engine.providers.vault import OwnerCredentialVault, VaultConflictError, VaultError
from vayu_engine.research.providers import provider_capabilities
from vayu_engine.research.retrieval import PublicSourceRetriever, extract_pdf_pages
from vayu_engine.research.search import (
    ResearchEngine,
    ResearchSecurityError,
    compare_options,
    extract_retrieved_price_facts,
    validate_research_url,
)
from vayu_engine.safety.policy_engine import PolicyEngine, PolicyVerdict, RiskLevel
from vayu_engine.sandbox.executor import SandboxExecutor, SandboxViolationError
from vayu_engine.skills.registry import SkillRegistry, SkillValidationError, validate_manifest
from vayu_engine.tools.answer_language import (
    arithmetic_wording,
    education_outline,
    language_supported,
    outline_support,
)
from vayu_engine.tools.attachments import (
    AttachmentError,
    decode_attachment,
    parse_attachment,
    safe_filename,
    summarize_attachment,
)
from vayu_engine.tools.boundaries import BoundaryError, calculate
from vayu_engine.tools.calculator import CalculatorError, convert_units, safe_calculate
from vayu_engine.tools.code_inspector import inspect_scoped_project
from vayu_engine.tools.data_analysis import analyze_csv, generate_svg_chart
from vayu_engine.tools.documents import analyze_document, generate_artifact
from vayu_engine.tools.exporters import (
    UNSUPPORTED_EXPORT_FORMATS,
    bundled_font_assets,
    export_multilingual_markdown,
    export_pdf,
    export_slides_html,
    export_xlsx,
    revise_document_copy,
    share_document_copy,
)
from vayu_engine.tools.external_form import ExternalFormError, ExternalFormGate
from vayu_engine.tools.file_ops import (
    BulkFileOperationManager,
    FileOperationError,
    FileSecurityError,
    list_authorized_files,
    resolve_file_id,
)
from vayu_engine.tools.notes_store import NotesAndConversationsStore
from vayu_engine.tools.registry import ToolRegistry
from vayu_engine.tools.reminder_time import ReminderTimeError
from vayu_engine.tools.reminder_time import reminder_utc as convert_reminder_utc
from vayu_engine.tools.tutor import classify_tutor_request, review_subjects, tutor_reply
from vayu_engine.voice.local_speech import (
    LocalSpeech,
    SpeechBusy,
    SpeechFailed,
    SpeechUnavailable,
)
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
    attachment_ids: list[str] | None = Field(default=None, max_length=8)


class ExternalFormPreviewRequest(Input):
    recipient: str = Field(min_length=1, max_length=120)
    contents: str = Field(min_length=1, max_length=1500)
    ttl_seconds: int = Field(default=300, ge=0, le=3600)


class ExternalFormReviseRequest(Input):
    plan_id: str = Field(min_length=1, max_length=64)
    recipient: str = Field(min_length=1, max_length=120)
    contents: str = Field(min_length=1, max_length=1500)
    ttl_seconds: int = Field(default=300, ge=0, le=3600)


class ExternalFormSubmitRequest(Input):
    plan_id: str = Field(min_length=1, max_length=64)
    approval_id: str | None = Field(default=None, max_length=64)
    approval_digest: str | None = Field(default=None, max_length=128)


class ExternalFormPlanRequest(Input):
    plan_id: str = Field(min_length=1, max_length=64)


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
    handoff: StrictBool = False


class ProviderCheckRequest(Input):
    provider: str | None = Field(default=None, max_length=64)
    simulated_status: int | None = Field(default=None, ge=100, le=599)
    retry_after: int | None = Field(default=None, ge=1, le=86400)
    quota_exhausted: StrictBool = False


class ProviderBackoffRequest(Input):
    delay_ms: int = Field(ge=50, le=5000)
    retry_after_ms: int | None = Field(default=None, ge=0, le=5000)


class ProviderStageRequest(Input):
    task_id: str = Field(min_length=1, max_length=80)
    partial: str = Field(min_length=1, max_length=2000)


class ProviderStageCloseRequest(Input):
    task_id: str = Field(min_length=1, max_length=80)


class ReasonStageRequest(Input):
    task_id: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=500)
    dependencies: list[str] = Field(default_factory=list, max_length=8)


class ReasonResumeRequest(Input):
    dependencies: list[str] = Field(default_factory=list, max_length=8)


class HygienePlanRequest(Input):
    finding_path: str = Field(min_length=1, max_length=180)


class QueueTaskRequest(Input):
    label: str = Field(min_length=1, max_length=80)


class ProviderRetryRequest(Input):
    preferred_model: str = Field(min_length=1, max_length=80)
    simulated_status: int = Field(ge=100, le=599)
    expression: str = Field(min_length=1, max_length=80)
    require_vision: StrictBool = False


class ProviderNetworkFaultRequest(Input):
    fault: str = Field(pattern="^(dns|tls|disconnect|slow)$")
    expression: str = Field(default="2 + 2", min_length=1, max_length=80)
    task_id: str = Field(min_length=1, max_length=80)
    partial: str = Field(default="partial answer", min_length=1, max_length=200)


def reminder_utc(value: str, timezone: str) -> str:
    try:
        return convert_reminder_utc(value, timezone)
    except ReminderTimeError as exc:
        raise HTTPException(422, exc.code) from exc


def _reminder_quiet(local_dt: datetime, quiet_start: str | None, quiet_end: str | None) -> bool:
    if not quiet_start or not quiet_end:
        return False
    start_h, start_m = (int(part) for part in quiet_start.split(":", 1))
    end_h, end_m = (int(part) for part in quiet_end.split(":", 1))
    current = local_dt.hour * 60 + local_dt.minute
    start = start_h * 60 + start_m
    end = end_h * 60 + end_m
    if start == end:
        return False
    if start < end:
        return start <= current < end
    return current >= start or current < end


class ReminderRequest(Input):
    title: str = Field(min_length=1, max_length=200)
    due_at: str = Field(min_length=10, max_length=64)
    timezone: str = Field(default="UTC", min_length=1, max_length=64)
    private: StrictBool = True
    idempotency_key: str | None = Field(default=None, max_length=100)


class PlanTaskInput(Input):
    title: str = Field(min_length=1, max_length=120)
    duration_minutes: int | None = Field(default=None, ge=1, le=1440)
    depends_on: list[str] = Field(default_factory=list, max_length=8)
    date: str | None = Field(default=None, max_length=32)
    decision: str | None = Field(default=None, max_length=120)
    status: str = Field(default="open", pattern="^(open|completed|cancelled)$")


class PlanCreateRequest(Input):
    goal: str = Field(min_length=1, max_length=200)
    deadline: str | None = Field(default=None, max_length=32)
    constraint_minutes: int | None = Field(default=None, ge=1, le=10080)
    timezone: str = Field(default="UTC", min_length=1, max_length=64)
    dates: list[str] = Field(default_factory=list, max_length=14)
    tasks: list[PlanTaskInput] = Field(default_factory=list, max_length=12)
    materials: list[str] = Field(default_factory=list, max_length=12)
    authorize_reminder: bool = False
    action: str | None = Field(default=None, max_length=24)


class PlanPatchRequest(Input):
    tasks: list[PlanTaskInput] | None = Field(default=None, max_length=12)
    decisions: list[str] | None = Field(default=None, max_length=12)


class TodoCreateRequest(Input):
    title: str = Field(min_length=1, max_length=200)
    idempotency_key: str | None = Field(default=None, max_length=100)


class TodoPatchRequest(Input):
    title: str | None = Field(default=None, max_length=200)
    status: str | None = Field(default=None, pattern="^(open|completed|cancelled)$")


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


class SpeechScopeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    selection: str = Field(pattern="^(local|cloud_speech)$")
    consent: StrictBool = False
    approved_scope: str = Field(pattern="^(local_transcription|cloud_speech)$")


class TranscriptReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=4000)
    destination: str = Field(default="cloud_model", pattern="^cloud_model$")


class PreferenceRequest(Input):
    key: str
    value: str
    purpose: str = "user_requested"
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


class ProjectSummaryCorrectionRequest(Input):
    correction: str = Field(min_length=1, max_length=500)


class CreateRoutineRequest(Input):
    name: str
    trigger: str
    command_template: str
    suggested_by_vayu: bool = False


class RoutineTickRequest(Input):
    now_utc: str = Field(min_length=10, max_length=64)
    source_path: str = Field(min_length=1, max_length=180)
    deadline_seconds: int = Field(default=600, ge=1, le=3600)


class RoutineResumeRequest(Input):
    now_utc: str = Field(min_length=10, max_length=64)


class MemoryPreviewRequest(Input):
    key: str = Field(min_length=1, max_length=80)
    action: str = Field(min_length=1, max_length=20)
    value: str | None = Field(default=None, max_length=500)


class MemoryDeleteExecuteRequest(Input):
    preview_id: str = Field(min_length=1, max_length=80)


class UpdateRoutineRequest(Input):
    status: RoutineStatus


class UpdatePermissionRequest(Input):
    granted: StrictBool
    account_id: str | None = None
    expires_at: str | None = Field(default=None, max_length=40)
    device_id: str | None = Field(default=None, max_length=80)


class AddCredentialRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = Field(min_length=1, max_length=40)
    label: str = Field(min_length=1, max_length=80)
    secret_value: str = Field(min_length=12, max_length=512)
    project_group: str = Field(default="default", max_length=64)
    quota_identity: str = Field(default="unknown", max_length=64)
    models: list[str] = Field(default_factory=list, max_length=20)
    endpoint: str | None = Field(default=None, max_length=500)


class RotateCredentialRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    new_secret_value: str = Field(min_length=12, max_length=512)
    expected_version: int = Field(ge=1)
    overlap_seconds: int = Field(default=0, ge=0, le=86400)
    label: str | None = Field(default=None, max_length=80)


class CancelRotationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_version: int = Field(ge=1)


class CredentialStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern="^(enabled|disabled|revoked)$")
    expected_version: int | None = Field(default=None, ge=1)


class CredentialTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    simulated_status: int | None = Field(default=None, ge=100, le=599)
    quota_exhausted: bool = False


class CatalogToggleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool


class DiscoveredModelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_id: str = Field(min_length=1, max_length=200)
    modalities: list[str] = Field(min_length=1, max_length=8)


class CatalogRefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    endpoint: str = Field(min_length=8, max_length=200)
    max_models: int = Field(default=8, ge=1, le=32)
    discovered: list[DiscoveredModelRequest] = Field(default_factory=list, max_length=32)


class WorkflowBriefRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=300)
    relative_path: str = Field(min_length=1, max_length=120)
    test_fixture: str | None = Field(default=None, max_length=40)
    halt_after_research: StrictBool = False
    halt_during_render: StrictBool = False


class WorkflowResumeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workflow_id: str = Field(min_length=1, max_length=80)
    test_fixture: str | None = Field(default=None, max_length=40)


class WorkflowSheetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: str = Field(min_length=1, max_length=12000)
    relative_path: str = Field(min_length=1, max_length=120)
    halt_before_write: StrictBool = False


class WorkflowSheetResumeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workflow_id: str = Field(min_length=1, max_length=80)


class WorkflowChartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    relative_path: str = Field(min_length=1, max_length=120)
    title: str = Field(default="Series", max_length=80)
    labels: list[str] = Field(min_length=1, max_length=20)
    values: list[float] = Field(min_length=1, max_length=20)
    claim: str = Field(default="", max_length=240)
    bullet: str = Field(default="", max_length=2000)
    format: str = Field(default="slides_html", max_length=24)
    halt_after_chart: StrictBool = False


class WorkflowChartResumeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workflow_id: str = Field(min_length=1, max_length=80)


class WorkflowMultilingualRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    relative_path: str = Field(min_length=1, max_length=120)
    title: str = Field(default="Language sample", max_length=80)
    text: str = Field(min_length=1, max_length=4000)
    format: str = Field(default="md", max_length=24)
    font_url: str = Field(default="", max_length=300)
    halt_during_font_load: StrictBool = False


class WorkflowMultilingualResumeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workflow_id: str = Field(min_length=1, max_length=80)


class TaskRouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=80000)
    require_vision: StrictBool = False
    require_tools: StrictBool = False
    critical: StrictBool = False
    feature: str | None = Field(default=None, max_length=40)


class ModelProbeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_ids: list[str] = Field(min_length=1, max_length=8)
    max_probes: int = Field(default=2, ge=1, le=8)


class ActiveModelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_id: str = Field(min_length=1, max_length=80)


class ProviderPrivacyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    retention: str = Field(pattern="^(provider_default|no_training|unavailable)$")


class BudgetUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    monthly_limit_usd: float | None = Field(default=None, ge=0, le=100000)
    per_task_limit_usd: float | None = Field(default=None, ge=0, le=1000)
    alert_threshold_pct: int | None = Field(default=None, ge=1, le=100)
    hard_stop: StrictBool | None = None
    preview_threshold_usd: float | None = Field(default=None, ge=0, le=1000)
    search_call_limit: int | None = Field(default=None, ge=0, le=100000)
    daily_limit_usd: float | None = Field(default=None, ge=0, le=100000)
    paid_fallback_authorized: StrictBool | None = None


class FallbackOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_ids: list[str] = Field(min_length=1, max_length=8)


class SpendPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_id: str = Field(min_length=1, max_length=80)
    tokens: int = Field(ge=1, le=100000)


class SpendCompleteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    actual_tokens: int | None = Field(default=None, ge=0, le=100000)
    input_tokens: int | None = Field(default=None, ge=0, le=100000)
    output_tokens: int | None = Field(default=None, ge=0, le=100000)
    cache_tokens: int | None = Field(default=None, ge=0, le=100000)
    tool_tokens: int | None = Field(default=None, ge=0, le=100000)


class ResearchQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=300)
    domain_filter: str = Field(default="", max_length=120)
    freshness_days: int | None = Field(default=None, ge=1, le=3650)
    limit: int = Field(default=4, ge=1, le=8)
    preset: str = Field(default="standard", pattern="^(quick|standard|deep)$")
    test_fixture: str | None = Field(default=None, max_length=40)
    target_url: str | None = Field(default=None, max_length=500)
    proposed_answer: str | None = Field(default=None, max_length=1000)
    force_refresh: StrictBool = False
    preferred_provider: str | None = Field(default=None, pattern="^(tavily|brave)$")
    require_general_search: StrictBool = False
    locale: str = Field(default="en", pattern="^[a-z]{2}(-[A-Za-z]{2})?$", max_length=8)
    page: int = Field(default=1, ge=1, le=10)
    cancel: StrictBool = False
    halt_after_sources: StrictBool = False


class BulkFilePreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operations: list[dict[str, Any]] = Field(min_length=1, max_length=100)


class BulkFileExecuteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan_id: str = Field(min_length=1, max_length=64)
    approval_id: str = Field(min_length=1, max_length=64)
    payload_hash: str = Field(min_length=64, max_length=64)


class BulkFileCancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan_id: str = Field(min_length=1, max_length=64)


class BulkFileReviseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan_id: str = Field(min_length=1, max_length=64)
    destination: str = Field(min_length=1, max_length=240)


class BulkFileRollbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    batch_id: str = Field(min_length=1, max_length=64)
    confirmed: StrictBool = False
    max_operations: int | None = Field(default=None, ge=1, le=100)


class FetchUrlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(min_length=8, max_length=500)
    max_bytes: int | None = Field(default=None, ge=1024, le=2_000_000)


class UpdateResearchSourcesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pin_ids: list[str] | None = Field(default=None, max_length=20)
    exclude_ids: list[str] | None = Field(default=None, max_length=20)


class ResearchPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hide_private_previews: StrictBool


class CompareOptionsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    options: list[dict[str, Any]] = Field(default_factory=list, max_length=10)
    region: str = Field(default="", max_length=24)
    target_unit: str = Field(default="", max_length=24)
    research_id: str = Field(default="", max_length=80)


class DataAnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: str = Field(max_length=12000)
    group_by: str | None = Field(default=None, max_length=64)
    value_col: str | None = Field(default=None, max_length=64)


class DataChartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=120)
    labels: list[str] = Field(min_length=1, max_length=20)
    values: list[float] = Field(min_length=1, max_length=20)
    unit: str = Field(default="", max_length=32)


class ExportArtifactRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    format: str = Field(min_length=1, max_length=24)
    relative_path: str = Field(min_length=1, max_length=160)
    title: str = Field(default="Vayu Artifact", max_length=120)
    content: str = Field(default="", max_length=12000)
    sections: list[dict[str, str]] = Field(default_factory=list, max_length=20)
    citations: list[str] = Field(default_factory=list, max_length=20)
    sheet_name: str = Field(default="Sheet1", max_length=31)
    include_references: bool = False
    locale: str = Field(default="en", pattern="^[a-z]{2}(-[A-Za-z]{2})?$", max_length=8)
    image_path: str | None = Field(default=None, max_length=160)
    headers: list[str] = Field(default_factory=list, max_length=20)
    rows: list[list[Any]] = Field(default_factory=list, max_length=100)
    slides: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    audience: str = Field(default="general", max_length=80)
    goal: str = Field(default="", max_length=160)
    outline_only: bool = False
    intent: str = Field(default="report", pattern="^(report|memo|checklist)$")
    duration_minutes: int = Field(default=10, ge=1, le=180)
    replace_index: int | None = Field(default=None, ge=0, le=40)
    approved_slides: list[dict[str, Any]] = Field(default_factory=list, max_length=40)


class ReviseArtifactRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_path: str = Field(min_length=1, max_length=160)
    target_path: str = Field(min_length=1, max_length=160)
    revised_content: str = Field(max_length=12000)


class ShareArtifactRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_path: str = Field(min_length=1, max_length=160)
    target_path: str = Field(min_length=1, max_length=160)
    redact_personal: bool = False


class NoteCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(default="", max_length=12000)
    tags: list[str] = Field(default_factory=list, max_length=10)
    idempotency_key: str | None = Field(default=None, max_length=100)


class NotePatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, max_length=120)
    content: str | None = Field(default=None, max_length=12000)
    tags: list[str] | None = Field(default=None, max_length=10)
    expected_revision: int | None = Field(default=None, ge=1)


class DraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str = Field(default="default", pattern="^[a-zA-Z0-9_-]{1,64}$")
    text: str = Field(default="", max_length=4000)


class DraftPreferenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    store_sensitive: StrictBool


class TelemetryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool


class ConversationCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(default="New topic", max_length=120)
    folder: str = Field(default="", max_length=48)


class ConversationPatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, max_length=120)
    folder: str | None = Field(default=None, max_length=48)
    pinned: StrictBool | None = None
    archived: StrictBool | None = None


class ConversationTurnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: str = Field(pattern="^(user|assistant)$")
    text: str = Field(min_length=1, max_length=1500)


class ScheduleCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=120)
    timezone: str = Field(default="UTC", max_length=64)
    interval_minutes: int = Field(default=60, ge=1, le=10080)
    start_at_utc: str = Field(min_length=10, max_length=64)
    end_at_utc: str | None = Field(default=None, max_length=64)
    private: StrictBool = False
    external_action: StrictBool = False
    authorized_external: StrictBool = False


class SchedulePreferenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quiet_start: str | None = Field(default=None, max_length=5)
    quiet_end: str | None = Field(default=None, max_length=5)
    timezone: str = Field(default="UTC", max_length=64)


class ReminderTickRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    now_utc: str = Field(min_length=10, max_length=64)


class SchedulePatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str | None = Field(default=None, pattern="^(active|paused|cancelled|expired)$")
    title: str | None = Field(default=None, min_length=1, max_length=120)
    interval_minutes: int | None = Field(default=None, ge=1, le=10080)
    next_run_utc: str | None = Field(default=None, min_length=10, max_length=64)
    end_at_utc: str | None = Field(default=None, min_length=10, max_length=64)


class ScheduleCapRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    account_id: str | None = Field(default=None, max_length=64)
    provider_call_cap: int | None = Field(default=None, ge=0, le=100000)


class ScheduleTickRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    now_utc: str = Field(min_length=10, max_length=64)


class ResumeAgentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    checkpoint_id: str = Field(min_length=1, max_length=80)


class NotificationEmitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dedup_key: str = Field(min_length=1, max_length=80)
    severity: str = Field(default="info", pattern="^(info|warn|error)$")
    message: str = Field(min_length=1, max_length=240)


class AttachmentInspectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(min_length=1, max_length=120)
    content_type: str = Field(min_length=1, max_length=80)
    size_bytes: int = Field(ge=0)
    question: str = Field(default="", max_length=300)
    require_vision: StrictBool = False


class AttachmentStoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(min_length=1, max_length=120)
    content_type: str = Field(min_length=1, max_length=80)
    content_base64: str = Field(min_length=1, max_length=7_000_000)
    task_id: str = Field(min_length=1, max_length=80)
    consent: StrictBool = False
    cancel: StrictBool = False


class DryIntentRequest(Input):
    fixture: str = Field(min_length=1, max_length=400)
    utterance: str = Field(min_length=1, max_length=200)


class UtterancePlanRequest(Input):
    context: str = Field(min_length=1, max_length=400)
    utterance: str = Field(min_length=1, max_length=240)


class DialoguePlanRequest(Input):
    session_id: str = Field(min_length=1, max_length=80)
    utterance: str = Field(min_length=1, max_length=240)
    fixture: str | None = Field(default=None, max_length=400)


class BoundaryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    group: str = Field(pattern="^D0[1-7]$")
    args: list[Any] = Field(min_length=1, max_length=12)


class AnswerAssistRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task: str = Field(pattern="^(math|education|quiz|plan_conflict|troubleshoot|creative)$")
    prompt: str = Field(min_length=1, max_length=1500)
    events: list[dict[str, str]] = Field(default_factory=list, max_length=20)
    error_text: str = Field(default="", max_length=1500)
    language: str = Field(default="en", pattern="^[a-z]{2}$", max_length=2)
    style: str = Field(default="", pattern="^(|beginner|concise|detailed)$")
    voice: str = Field(default="", max_length=40)
    audience: str = Field(default="", max_length=80)
    length: str = Field(default="", pattern="^(|short|medium|long)$")
    format: str = Field(default="", max_length=40)
    fictional_concept: str = Field(default="", max_length=120)
    media_kind: str = Field(default="text", pattern="^(text|storyboard|image|video)$")
    third_party_material: bool = False
    environment: str = Field(default="", max_length=80)
    expected_behavior: str = Field(default="", max_length=160)
    platform: str = Field(default="", max_length=24)


class StateRestoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    backup_blob: str = Field(min_length=10, max_length=500000)
    sha256: str | None = Field(default=None, max_length=64)


class MigrationApplyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cancel: StrictBool = False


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
    research_id: str | None = Field(default=None, max_length=40)
    overwrite: bool = False


class TutorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=500)
    research_id: str | None = Field(default=None, max_length=40)


class TutorReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subjects: list[str] = Field(min_length=1, max_length=8)


class CodeInspectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_name: str = Field(min_length=1, max_length=48)
    action: str = Field(default="list", max_length=24)
    relative_file: str | None = Field(default=None, max_length=160)
    proposed_patch: str | None = Field(default=None, max_length=8000)
    stack_trace: str | None = Field(default=None, max_length=4000)
    test_output: str | None = Field(default=None, max_length=4000)
    expected_behavior: str | None = Field(default=None, max_length=400)


class DesktopPollRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool
    pc_id: str | None = Field(default=None, pattern="^[0-9a-f]{32}$")


class DesktopResultRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: str = Field(pattern="^(done|failed|stopped|unverified)$")
    detail: str = Field(min_length=1, max_length=240)
    seen: Seen | None = None
    code: str | None = Field(default=None, pattern="^(not_run|put_back|kept)$")


def fits_job(job: DesktopJob, result: DesktopResultRequest) -> bool:
    """Whether the PC's extra fields belong to this kind of job and agree with its outcome."""
    done = result.outcome == "done"
    if (result.seen is not None) != (done and job.action == LOOK):
        return False
    if result.code == "not_run":
        return job.action == CHECK and result.outcome == "failed"
    if result.code:
        return done and (job.action == UNPLACE or (job.action == CHECK and job.params["back"]))
    return True


@dataclass
class VayuRuntime:
    config: VayuConfig
    policy: PolicyEngine
    memory: MemoryStore
    audit: AuditLogger
    sandbox: SandboxExecutor
    tools: ToolRegistry
    voice: VoicePipeline
    speech: LocalSpeech
    orchestrator: AgentOrchestrator
    checkpoints: StateCheckpointStore
    providers: ProviderRouter
    vault: OwnerCredentialVault
    research: ResearchEngine
    retriever: PublicSourceRetriever
    skills: SkillRegistry
    notes_store: NotesAndConversationsStore
    drafts: DraftStore
    sqlite: SQLiteDurableStore
    file_ops: BulkFileOperationManager
    external_forms: ExternalFormGate
    analyses: dict[str, dict[str, Any]]
    export_cancels: set[tuple[str, str]]
    workflows: WorkflowStore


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
    tools = ToolRegistry(
        sandbox=sandbox,
        memory=memory,
        data_dir=cfg.data_dir,
        allowed_hosts=cfg.allowed_hosts,
    )
    voice = VoicePipeline(latency_budget_ms=cfg.voice_latency_budget_ms)
    notes_store = NotesAndConversationsStore(cfg.data_dir / "notes.enc", memory._fernet)
    drafts = DraftStore(cfg.data_dir / "drafts.enc", memory._fernet)
    orchestrator = AgentOrchestrator(
        policy=policy,
        memory=memory,
        audit=audit,
        tools=tools,
        voice=voice,
        notes_store=notes_store,
    )
    checkpoints = StateCheckpointStore(cfg.data_dir / "state_checkpoint.enc", memory._fernet)
    providers = ProviderRouter(
        active_provider=cfg.llm_provider,
        active_model=cfg.llm_model,
        api_key_configured=bool(cfg.llm_api_key),
    )
    providers.attach_spend_store(cfg.data_dir / "spend_ledger.enc", memory._fernet)
    orchestrator.context_limit_source = providers.documented_context_limit
    vault = OwnerCredentialVault(cfg.data_dir / "owner_credentials.enc", memory._fernet)
    vault.discover_env_credentials(actor_role="owner")
    providers.sync_configured_from_vault(vault)
    retriever = PublicSourceRetriever()
    research = ResearchEngine(
        vault=vault,
        retriever=retriever,
        checkpoint_path=cfg.data_dir / "research.enc",
        cipher=memory._fernet,
    )
    skills = SkillRegistry()
    sqlite = SQLiteDurableStore(
        cfg.data_dir / "vayu_state.db",
        memory._fernet,
        migrate=cfg.migrate_on_start,
    )
    orchestrator.durable_store = sqlite
    file_ops = BulkFileOperationManager(memory._fernet)
    external_forms = ExternalFormGate(cfg.data_dir / "external_forms.enc", memory._fernet)
    return VayuRuntime(
        config=cfg,
        policy=policy,
        memory=memory,
        audit=audit,
        sandbox=sandbox,
        tools=tools,
        voice=voice,
        speech=LocalSpeech(cfg.speech_dir),
        orchestrator=orchestrator,
        checkpoints=checkpoints,
        providers=providers,
        vault=vault,
        research=research,
        retriever=retriever,
        skills=skills,
        notes_store=notes_store,
        drafts=drafts,
        sqlite=sqlite,
        file_ops=file_ops,
        external_forms=external_forms,
        analyses={},
        export_cancels=set(),
        workflows=WorkflowStore(cfg.data_dir / "workflows.enc", memory._fernet),
    )


def create_app(config: VayuConfig | None = None) -> FastAPI:
    runtime = build_runtime(config)

    app = FastAPI(
        title="Vayu Agent Engine",
        description="The unseen force that moves the world.",
        version="0.4.0",
    )
    app.state.vayu = runtime

    protect(app, runtime.config)
    seen: dict[str, str | None] = {}
    reminders: dict[str, dict[str, Any]] = {}
    todos: dict[str, dict[str, Any]] = {}
    plans: dict[str, dict[str, Any]] = {}
    attachments: dict[str, dict[str, Any]] = {}
    attachment_path = runtime.config.data_dir / "attachments.enc"

    def _attachment_digest(item: dict[str, Any]) -> str:
        payload = {
            "attachment_id": item.get("attachment_id"),
            "account_id": item.get("account_id"),
            "task_id": item.get("task_id"),
            "filename": item.get("filename"),
            "status": item.get("status"),
            "extracted_text": item.get("extracted_text") or "",
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

    def _save_attachments() -> None:
        attachment_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema_version": 1, "items": list(attachments.values())}
        encrypted = runtime.memory._fernet.encrypt(json.dumps(payload, sort_keys=True).encode("utf-8"))
        tmp = attachment_path.with_suffix(".tmp")
        tmp.write_bytes(encrypted)
        os.replace(tmp, attachment_path)

    def _load_attachments() -> None:
        if not attachment_path.exists():
            return
        try:
            raw = runtime.memory._fernet.decrypt(attachment_path.read_bytes())
            payload = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError, json.JSONDecodeError, InvalidToken) as exc:
            raise RuntimeError("attachment_store_unreadable") from exc
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise RuntimeError("attachment_store_unreadable")
        items = payload.get("items") or []
        if not isinstance(items, list):
            raise TypeError("attachment_store_unreadable")
        for item in items:
            if not isinstance(item, dict) or item.get("integrity_sha256") != _attachment_digest(item):
                raise RuntimeError("attachment_integrity_failed")
            attachments[str(item["attachment_id"])] = item

    _load_attachments()
    memory_deletes: dict[str, dict[str, Any]] = {}
    memory_delete_path = runtime.config.data_dir / "memory_deletes.enc"
    memory_delete_lock = threading.Lock()

    def _save_memory_deletes() -> None:
        memory_delete_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema_version": 1, "items": list(memory_deletes.values())}
        encrypted = runtime.memory._fernet.encrypt(json.dumps(payload, sort_keys=True).encode("utf-8"))
        tmp = memory_delete_path.with_suffix(".tmp")
        tmp.write_bytes(encrypted)
        os.replace(tmp, memory_delete_path)

    def _load_memory_deletes() -> None:
        if not memory_delete_path.exists():
            return
        try:
            raw = runtime.memory._fernet.decrypt(memory_delete_path.read_bytes())
            payload = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError, json.JSONDecodeError, InvalidToken) as exc:
            raise RuntimeError("memory_delete_store_unreadable") from exc
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise RuntimeError("memory_delete_store_unreadable")
        items = payload.get("items") or []
        if not isinstance(items, list):
            raise TypeError("memory_delete_store_unreadable")
        for item in items:
            if not isinstance(item, dict) or not item.get("preview_id"):
                raise RuntimeError("memory_delete_store_unreadable")
            memory_deletes[str(item["preview_id"])] = item

    def _memory_fingerprint(account_id: str, key: str) -> tuple[str | None, str | None, str | None]:
        pref = runtime.memory.get_preference(key, account_id=account_id)
        if pref is None:
            return None, None, None
        raw = f"{pref.account_id}\n{pref.key}\n{pref.value}\n{pref.updated_at}"
        return pref.value, pref.updated_at, hashlib.sha256(raw.encode("utf-8")).hexdigest()

    _load_memory_deletes()
    routine_runs: dict[str, dict[str, Any]] = {}
    routine_run_path = runtime.config.data_dir / "routine_runs.enc"
    routine_run_lock = threading.Lock()

    def _save_routine_runs() -> None:
        routine_run_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema_version": 1, "items": list(routine_runs.values())}
        encrypted = runtime.memory._fernet.encrypt(json.dumps(payload, sort_keys=True).encode("utf-8"))
        tmp = routine_run_path.with_suffix(".tmp")
        tmp.write_bytes(encrypted)
        os.replace(tmp, routine_run_path)

    def _load_routine_runs() -> None:
        if not routine_run_path.exists():
            return
        try:
            raw = runtime.memory._fernet.decrypt(routine_run_path.read_bytes())
            payload = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError, json.JSONDecodeError, InvalidToken) as exc:
            raise RuntimeError("routine_run_store_unreadable") from exc
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise RuntimeError("routine_run_store_unreadable")
        items = payload.get("items") or []
        if not isinstance(items, list):
            raise TypeError("routine_run_store_unreadable")
        for item in items:
            if not isinstance(item, dict) or not item.get("run_id"):
                raise RuntimeError("routine_run_store_unreadable")
            routine_runs[str(item["run_id"])] = item

    def _routine_source(account_id: str, source_path: str):
        parts = source_path.replace("\\", "/").split("/")
        if source_path.startswith(("/", "\\")) or ".." in parts or "" in parts:
            raise HTTPException(403, "source_path_rejected")
        account = hashlib.sha256(account_id.encode()).hexdigest()
        root = (runtime.config.data_dir / "file_grants" / account).resolve()
        target = (root / source_path).resolve()
        if root not in target.parents and target != root:
            raise HTTPException(403, "source_path_rejected")
        return target

    def _routine_draft_path(account_id: str, routine_id: str, slot: str):
        account = hashlib.sha256(account_id.encode()).hexdigest()
        root = runtime.config.data_dir / "file_grants" / account / "routine-drafts"
        root.mkdir(parents=True, exist_ok=True)
        safe_slot = slot.replace(":", "")
        return root / f"{routine_id}-{safe_slot}.md"

    def _parse_now(now_utc: str) -> datetime:
        parsed = datetime.fromisoformat(now_utc)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    _load_routine_runs()
    reason_stages: dict[str, dict[str, Any]] = {}
    reason_stage_path = runtime.config.data_dir / "reason_stages.enc"
    hygiene_plans: dict[str, dict[str, Any]] = {}
    hygiene_plan_path = runtime.config.data_dir / "hygiene_plans.enc"

    def _save_encrypted_items(path, items: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema_version": 1, "items": items}
        encrypted = runtime.memory._fernet.encrypt(json.dumps(payload, sort_keys=True).encode("utf-8"))
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(encrypted)
        os.replace(tmp, path)

    def _load_encrypted_items(path, label: str) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        try:
            raw = runtime.memory._fernet.decrypt(path.read_bytes())
            payload = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError, json.JSONDecodeError, InvalidToken) as exc:
            raise RuntimeError(label) from exc
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise RuntimeError(label)
        items = payload.get("items") or []
        if not isinstance(items, list):
            raise TypeError(label)
        return [item for item in items if isinstance(item, dict)]

    for item in _load_encrypted_items(reason_stage_path, "reason_stage_store_unreadable"):
        if item.get("task_id") and item.get("account_id"):
            reason_stages[f"{item['account_id']}:{item['task_id']}"] = item
    for item in _load_encrypted_items(hygiene_plan_path, "hygiene_plan_store_unreadable"):
        if item.get("plan_id"):
            hygiene_plans[str(item["plan_id"])] = item
    runtime.orchestrator.reminders = reminders
    event_log: deque[dict[str, Any]] = deque(maxlen=200)
    event_seq = 0
    ws_subscribers: list[tuple[asyncio.Queue, str]] = []
    stream_logs: dict[str, dict[str, Any]] = {}
    stream_order: deque[str] = deque()
    app.state.stream_logs = stream_logs
    app.state.backoff = BackoffGate()
    app.state.task_queue = BoundedTaskQueue(cap=2)
    app.state.task_admit_lock = threading.Lock()

    def _reject_if_storage_full(incoming_bytes: int) -> None:
        limit = runtime.config.storage_limit_bytes
        if limit is None:
            return
        used = directory_bytes(runtime.config.data_dir)
        if used + incoming_bytes > limit:
            raise HTTPException(507, "storage_limit_exceeded")

    # Load durable checkpoint safely without overwriting valid files on error
    app.state.checkpoint_ok = True
    app.state.checkpoint_conflicts = []
    app.state.backup_hold = False
    try:
        loaded = runtime.checkpoints.load()
        app.state.checkpoint_conflicts = list(loaded.get("conflicts") or [])
        restored = {}
        for tid, raw_task in loaded["tasks"].items():
            task = TaskSession.model_validate(raw_task)
            if task.task_id != tid or not raw_task.get("account_id"):
                raise CheckpointError("Invalid task identity")
            restored[tid] = task
        for key, tid in loaded["idempotency"].items():
            if tid in restored and key.partition(":")[0] != restored[tid].account_id:
                raise CheckpointError("Invalid task ownership")
        runtime.orchestrator.tasks.update(restored)
        runtime.orchestrator.recover_interrupted()
        seen.update(loaded["idempotency"])
        for event_id, event in loaded["calendar_events"].items():
            restored_event = dict(event)
            restored_event.setdefault("account_id", "owner")
            runtime.tools.calendar_events[event_id] = restored_event
        reminders.update(loaded["reminders"])
        todos.update(loaded.get("todos") or {})
        plans.update(loaded.get("plans") or {})
        # Older snapshots also stored unscoped session aliases. Never reuse those.
        runtime.orchestrator.session_context.update(
            {k: v for k, v in loaded["session_context"].items() if ":" in k}
        )
    except (CheckpointError, ValueError):
        app.state.checkpoint_ok = False

    app.state.workflow_ok = True
    app.state.workflow_records = {}
    try:
        app.state.workflow_records = runtime.workflows.load()
    except WorkflowStoreError:
        app.state.workflow_ok = False

    incident_store = IncidentStore(runtime.config.data_dir / "incidents.enc", runtime.memory._fernet)
    app.state.incident_ok = True
    app.state.incidents = []
    try:
        app.state.incidents = incident_store.load()
    except IncidentStoreError:
        app.state.incident_ok = False

    def _record_incident(kind: str, *, containment: str, rollback: str, detail: dict[str, Any]) -> dict[str, Any]:
        if not app.state.incident_ok:
            raise HTTPException(503, "incident_recovery_required")
        now = datetime.now(UTC).isoformat()
        record = {
            "incident_id": "inc_" + uuid.uuid4().hex[:12],
            "kind": kind,
            "timeline": [
                {"at": now, "event": "detected"},
                {"at": now, "event": "contained"},
            ],
            "containment": containment,
            "rollback": rollback,
            "detail": detail,
        }
        blob = json.dumps(record)
        if re.search(r"sk-[A-Za-z0-9_\-]{8,}|AIza[A-Za-z0-9_\-]{10,}", blob):
            raise HTTPException(500, "incident_secret_rejected")
        app.state.incidents.append(record)
        incident_store.save(app.state.incidents)
        return record

    pause_path = runtime.config.data_dir / "agent_pause.json"

    def _checkpoint_id() -> str:
        path = runtime.checkpoints.path
        if not path.is_file():
            return "none"
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def _load_pause() -> dict[str, Any]:
        if not pause_path.is_file():
            return {"paused": False, "checkpoint_id": None}
        try:
            data = json.loads(pause_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {"paused": True, "checkpoint_id": None}
        return {
            "paused": bool(data.get("paused")),
            "checkpoint_id": data.get("checkpoint_id"),
        }

    app.state.agent_pause = _load_pause()
    app.state.speech_scopes: dict[str, dict[str, Any]] = {}

    def _speech_scope(account_id: str) -> dict[str, Any]:
        return app.state.speech_scopes.setdefault(
            account_id,
            {
                "provider": "local",
                "cloud_speech_authorized": False,
                "consent": False,
                "approved_scope": "local_transcription",
                "cloud_speech_available": False,
                "uploaded": False,
            },
        )

    def _save_pause() -> None:
        pause_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = pause_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(app.state.agent_pause), encoding="utf-8")
        temporary.replace(pause_path)

    def _require_running() -> None:
        if app.state.agent_pause.get("paused"):
            raise HTTPException(409, "agent_paused")

    persist_lock = threading.RLock()

    def persist_state() -> None:
        if not app.state.checkpoint_ok:
            raise HTTPException(503, "checkpoint_recovery_required")
        try:
            with persist_lock:
                runtime.checkpoints.save(
                    tasks={
                        k: v.model_dump(mode="json")
                        for k, v in list(runtime.orchestrator.tasks.items())[-200:]
                    },
                    idempotency=seen,
                    calendar_events=runtime.tools.calendar_events,
                    reminders=reminders,
                    session_context=runtime.orchestrator.session_context,
                    todos=todos,
                    plans=plans,
                )
        except (OSError, CheckpointError):
            app.state.checkpoint_ok = False
            raise HTTPException(503, "checkpoint_recovery_required") from None

    runtime.orchestrator.persist_hook = persist_state
    runtime.orchestrator.crash_after_checkpoint = os.getenv("VAYU_CRASH_AFTER_CHECKPOINT") == "1"
    runtime.orchestrator.withhold_receipt = os.getenv("VAYU_WITHHOLD_RECEIPT") == "1"
    stage = os.getenv("VAYU_CRASH_STAGE", "")
    runtime.orchestrator.crash_stage = stage if stage in {"intent", "target", "receipt"} else ""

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

    def publish(task: TaskSession) -> None:
        persist_state()
        emit_event("task.updated", task.task_id, task.account_id, {"status": task.status.value})

    def device_removed(device_id: str) -> None:
        # The device is already locked out, so a storage fault must not make this look undone.
        for task in runtime.orchestrator.device_removed(device_id):
            with contextlib.suppress(HTTPException):
                publish(task)

    app.state.device_removed = device_removed

    def expire_desktop_jobs() -> None:
        for task in runtime.orchestrator.expire_desktop_jobs():
            publish(task)

    @app.post("/desktop/poll")
    def desktop_poll(req: DesktopPollRequest, request: Request) -> dict[str, Any]:
        """The PC's heartbeat. It also collects the next approved job and any stop signal."""
        acct, device = req_account(request), request.state.device_id
        desktop = runtime.tools.desktop
        permitted = runtime.memory.permission_granted("desktop.control", acct, device)
        if req.enabled and permitted:
            expire_desktop_jobs()
            job, stop = desktop.poll(acct, device, req.pc_id)
        else:
            for task in runtime.orchestrator.drop_revoked_desktop_jobs(acct):
                publish(task)
            desktop.leave(acct, device)
            expire_desktop_jobs()
            job, stop = None, True
        return {
            "job": {
                "job_id": job.job_id,
                "step_id": job.step_id,
                "action": job.action,
                "params": job.params,
                "age_ms": round((desktop.now() - job.authorised_at) * 1000),
            }
            if job
            else None,
            "stop": stop,
            "permitted": permitted,
        }

    @app.post("/desktop/jobs/{job_id}/result")
    def desktop_result(job_id: str, req: DesktopResultRequest, request: Request) -> dict[str, bool]:
        waiting = runtime.tools.desktop.job(job_id)
        if waiting and not fits_job(waiting, req):
            raise HTTPException(422, "invalid_input")
        try:
            job = runtime.tools.desktop.finish(job_id, req_account(request), request.state.device_id)
        except KeyError:
            raise HTTPException(404, "unknown_job") from None
        except ValueError:
            raise HTTPException(409, "job_not_claimed") from None
        task = runtime.orchestrator.finish_desktop_job(job, req.outcome, req.detail, req.seen, req.code)
        if task:
            publish(task)
        return {"recorded": task is not None}

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "invalid_input"}, 422)

    @app.delete("/tasks")
    def clear(request: Request):
        acct = req_account(request)
        agent = runtime.orchestrator
        for tid in [k for k, task in agent.tasks.items() if task.account_id == acct]:
            runtime.tools.desktop.cancel(tid)
            del agent.tasks[tid]
        # Retain idempotency tombstones so clearing history cannot replay a write.
        for key in list(agent.session_context):
            if key.startswith(f"{acct}:"):
                del agent.session_context[key]
        retained = [evt for evt in event_log if evt["account_id"] != acct]
        event_log.clear()
        event_log.extend(retained)
        persist_state()
        return {"cleared": True}

    @app.delete("/memory/{collection}/{key}")
    def forget(collection: str, key: str, request: Request):
        fn = {
            "preferences": runtime.memory.delete_preference,
            "contacts": runtime.memory.delete_contact,
            "projects": runtime.memory.delete_project,
        }.get(collection)
        if not fn or not fn(key, account_id=req_account(request)):
            raise HTTPException(404, "unknown_record")
        return {"deleted": True}

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(runtime.config.cors_origins),
        allow_methods=["POST", "GET", "DELETE", "PATCH", "PUT"],
        expose_headers=["Server-Timing"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Vayu-Client-Version"],
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "agent": "vayu",
            "version": "0.4.0",
            "tagline": "The unseen force that moves the world.",
        }

    @app.get("/version")
    def version_handshake(request: Request) -> dict[str, Any]:
        client_ver = (request.headers.get("x-vayu-client-version") or "").strip()
        if not compatible_client(request.headers):
            return {
                "api_version": "0.4.0",
                "client_version": client_ver,
                "compatible": False,
                "min_supported_client": "0.1.0",
                "action_required": "upgrade_client",
            }
        return {
            "api_version": "0.4.0",
            "client_version": client_ver or "unknown",
            "compatible": True,
            "min_supported_client": "0.1.0",
            "features": ["ask", "plan", "agent", "research", "skills", "pdf_xlsx_slides", "notes", "schedules"],
        }

    @app.get("/ready")
    def ready() -> dict[str, Any]:
        return {
            "status": "ready" if app.state.checkpoint_ok else "degraded",
            "checkpoint_ok": app.state.checkpoint_ok,
        }

    @app.get("/owner/agent-state")
    def owner_agent_state(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        active_tasks = [
            {
                "task_id": task.task_id,
                "status": task.status.value,
                "account_id": task.account_id,
            }
            for task in runtime.orchestrator.tasks.values()
            if task.status.value in {"executing", "awaiting_confirmation", "planned"}
        ]
        active_schedules = [
            {"schedule_id": item["schedule_id"], "status": item["status"], "title": item["title"]}
            for item in runtime.sqlite.list_schedules(account_id="owner")
            if item.get("status") == "active"
        ]
        pause = app.state.agent_pause
        return {
            "paused": bool(pause.get("paused")),
            "checkpoint_id": pause.get("checkpoint_id") or _checkpoint_id(),
            "restart_command": "POST /owner/resume with the recorded checkpoint_id",
            "active_tasks": active_tasks,
            "active_schedules": active_schedules,
        }

    @app.post("/owner/pause")
    def owner_pause(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        app.state.agent_pause = {"paused": True, "checkpoint_id": _checkpoint_id()}
        _save_pause()
        return owner_agent_state(request)

    @app.post("/owner/resume")
    def owner_resume(req: ResumeAgentRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        pause = app.state.agent_pause
        if not pause.get("paused"):
            raise HTTPException(409, "agent_not_paused")
        recorded = pause.get("checkpoint_id")
        if req.checkpoint_id != recorded or _checkpoint_id() != recorded:
            raise HTTPException(409, "checkpoint_mismatch")
        app.state.agent_pause = {"paused": False, "checkpoint_id": recorded}
        _save_pause()
        return owner_agent_state(request)

    @app.get("/capabilities")
    def capabilities(request: Request) -> dict[str, Any]:
        pc_online = bool(runtime.tools.desktop.online(req_account(request)))
        return {
            "modes": [
                {"id": "ask", "label": "Ask", "status": "available", "side_effects": "read_only"},
                {"id": "plan", "label": "Plan", "status": "available", "side_effects": "proposal_only"},
                {"id": "agent", "label": "Agent", "status": "available", "side_effects": "policy_gated"},
                {"id": "research", "label": "Research", "status": "available", "side_effects": "read_only_grounded"},
            ],
            "omnipotent": False,
            "cloud_tasks": {
                "status": (
                    "unavailable"
                    if not any(
                        runtime.providers.provider_configured(name)
                        for name in ("gemini", "openai", "nvidia", "anthropic")
                    )
                    else "configured_unverified"
                ),
                "inference": "not_run",
            },
            "capability_catalog": [
                {"id": "question_answering", "mode": "ask", "side_effects": "read_only"},
                {"id": "research", "mode": "research", "side_effects": "read_only_grounded"},
                {"id": "planning", "mode": "plan", "side_effects": "proposal_only"},
                {"id": "artifact_generation", "tool": "files.sandbox", "side_effects": "permission_required"},
                {"id": "authorized_actions", "mode": "agent", "side_effects": "policy_gated"},
            ],
            "tools": [
                {
                    "id": "files.sandbox",
                    "label": "Sandbox notes & files",
                    "status": "permission_required",
                    "granted": runtime.memory.permission_granted(
                        "files.sandbox",
                        req_account(request),
                        getattr(request.state, "device_id", None),
                    ),
                    "operations": ["read", "write"],
                },
                {
                    "id": "calendar.events",
                    "label": "Calendar & reminders",
                    "status": "permission_required",
                    "granted": runtime.memory.permission_granted(
                        "calendar.events",
                        req_account(request),
                        getattr(request.state, "device_id", None),
                    ),
                    "operations": ["read", "write"],
                },
                {
                    "id": "voice.microphone",
                    "label": "Microphone & voice",
                    "status": "permission_required",
                    "granted": runtime.memory.permission_granted(
                        "voice.microphone",
                        req_account(request),
                        getattr(request.state, "device_id", None),
                    ),
                    "operations": ["read"],
                },
                {
                    "id": "browser.research",
                    "label": "Allowlisted browser links",
                    "status": "permission_required",
                    "granted": runtime.memory.permission_granted(
                        "browser.research",
                        req_account(request),
                        getattr(request.state, "device_id", None),
                    ),
                    "operations": ["read"],
                },
                {
                    "id": "apps.messaging",
                    "label": "Outbound messaging",
                    "status": "unavailable",
                    "reason": "No messaging provider connected. Preview only.",
                    "operations": ["draft"],
                },
                {
                    "id": "desktop.control",
                    "label": "PC control",
                    "status": "available" if pc_online else "unavailable",
                    "granted": runtime.memory.permission_granted(
                        "desktop.control",
                        req_account(request),
                        getattr(request.state, "device_id", None),
                    ),
                    "reason": None if pc_online else "Open Vayu on the PC and turn on PC control.",
                    "operations": ["write"],
                },
            ],
            "speech_languages": runtime.speech.languages(),
            "attachments": _attachment_capabilities(),
            "tutor": {
                "local": True,
                "provider_sent": False,
                "modes": ["answer", "explain", "hint", "solution", "practice", "notes", "example"],
            },
            "hard_blocks": [
                "financial_and_banking",
                "password_managers",
                "authenticator_2fa",
                "system_security_settings",
                "unapproved_installs",
            ],
            "production_verified": False,
            "feature_flags": {
                "live_provider": False,
                "coding_execute": False,
                "messaging_send": False,
            },
            "platform_matrix": {
                "backend": {"status": "available", "verified_here": "integration"},
                "browser": {"status": "api_available", "display_verified": False},
                "windows": {
                    "status": "available" if pc_online else "unavailable",
                    "reason": None if pc_online else "PC control is offline on this runner.",
                    "native_verified": False,
                },
                "android": {
                    "status": "unavailable",
                    "reason": "Android was not run on this runner.",
                    "native_verified": False,
                },
            },
            "integrations": [
                {
                    "id": "files.sandbox",
                    "prerequisites": ["paired_account", "files.sandbox"],
                    "writes": True,
                    "external": False,
                },
                {
                    "id": "browser.research",
                    "prerequisites": ["paired_account", "browser.research", "allowlisted_https"],
                    "writes": False,
                    "external": True,
                },
                {
                    "id": "provider",
                    "prerequisites": ["owner_credential", "adapter"],
                    "writes": False,
                    "external": True,
                    "live_calls": False,
                },
                {
                    "id": "desktop.control",
                    "prerequisites": ["paired_device", "desktop.control", "pc_online"],
                    "writes": True,
                    "external": False,
                    "status": "available" if pc_online else "unavailable",
                },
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
            code = 503 if str(exc) == "storage_unavailable" else 422
            raise HTTPException(code, str(exc)) from exc

    @app.post("/owner/credentials")
    def owner_add_credential(req: AddCredentialRequest, request: Request) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=True)
        try:
            if req.endpoint:
                try:
                    validate_research_url(req.endpoint, resolve_dns=True)
                except ResearchSecurityError as exc:
                    raise HTTPException(422, "private_endpoint_blocked") from exc
            item = runtime.vault.add_credential(
                actor_role=info["role"],
                actor_principal=info["principal_id"],
                provider=req.provider,
                label=req.label,
                secret_value=req.secret_value,
                project_group=req.project_group,
                quota_identity=req.quota_identity,
                models=req.models,
                endpoint=req.endpoint,
            )
            runtime.providers.sync_configured_from_vault(runtime.vault)
            return item
        except VaultConflictError as exc:
            raise HTTPException(409, str(exc)) from exc
        except VaultError as exc:
            code = 503 if str(exc) == "storage_unavailable" else 422
            raise HTTPException(code, str(exc)) from exc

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
            code = 503 if str(exc) == "storage_unavailable" else 422
            raise HTTPException(code, str(exc)) from exc

    @app.post("/owner/credentials/{credential_id}/rotation/cancel")
    def owner_cancel_credential_rotation(
        credential_id: str, req: CancelRotationRequest, request: Request
    ) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=True)
        try:
            item = runtime.vault.cancel_pending_rotation(
                credential_id,
                actor_role=info["role"],
                actor_principal=info["principal_id"],
                expected_version=req.expected_version,
            )
            runtime.providers.sync_configured_from_vault(runtime.vault)
            return item
        except KeyError as exc:
            raise HTTPException(404, "credential_not_found") from exc
        except VaultConflictError as exc:
            raise HTTPException(409, str(exc)) from exc
        except VaultError as exc:
            code = 503 if str(exc) == "storage_unavailable" else 422
            raise HTTPException(code, str(exc)) from exc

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
            if req.status == "revoked":
                _record_incident(
                    "credential_revoked",
                    containment="The credential was revoked and later use is refused.",
                    rollback="Restore only with a new owner-approved secret. The revoked secret is not written back.",
                    detail={"credential_id": credential_id, "status": "revoked"},
                )
            return item
        except KeyError as exc:
            raise HTTPException(404, "credential_not_found") from exc
        except VaultConflictError as exc:
            raise HTTPException(409, str(exc)) from exc
        except VaultError as exc:
            code = 503 if str(exc) == "storage_unavailable" else 422
            raise HTTPException(code, str(exc)) from exc

    @app.get("/owner/credentials/{credential_id}")
    def owner_get_credential(credential_id: str, request: Request) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=False)
        try:
            return runtime.vault.get_metadata(credential_id, actor_role=info["role"])
        except KeyError as exc:
            raise HTTPException(404, "credential_not_found") from exc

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
        except VaultError as exc:
            code = 503 if str(exc) == "storage_unavailable" else 422
            raise HTTPException(code, str(exc)) from exc

    @app.post("/owner/credentials/{credential_id}/test")
    def owner_test_credential(
        credential_id: str, req: CredentialTestRequest, request: Request
    ) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=False)
        try:
            result = runtime.vault.test_credential(
                credential_id,
                actor_role=info["role"],
                actor_principal=info["principal_id"],
                simulated_status=req.simulated_status,
                quota_exhausted=req.quota_exhausted,
            )
            runtime.providers.sync_configured_from_vault(runtime.vault)
            return result
        except KeyError as exc:
            raise HTTPException(404, "credential_not_found") from exc
        except VaultError as exc:
            code = 503 if str(exc) == "storage_unavailable" else 422
            raise HTTPException(code, str(exc)) from exc

    @app.post("/owner/catalog/nvidia/discover")
    def owner_discover_nvidia(request: Request) -> dict:
        app.state.require_owner(request, require_fresh_reauth=True)
        return nvidia_inventory(runtime.vault)

    @app.post("/owner/models/probe")
    def owner_probe_models(req: ModelProbeRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.probe_models(req.model_ids, max_probes=req.max_probes)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.patch("/owner/models/active")
    def owner_set_active_model(req: ActiveModelRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.set_active_model(req.model_id)
        except KeyError as exc:
            raise HTTPException(404, "model_not_found") from exc

    @app.patch("/owner/providers/{provider_id}/privacy")
    def owner_set_provider_privacy(
        provider_id: str, req: ProviderPrivacyRequest, request: Request
    ) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.set_privacy(provider_id, req.retention)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/owner/providers/{provider_id}/privacy")
    def owner_get_provider_privacy(provider_id: str, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return runtime.providers.privacy_for(provider_id)

    @app.post("/owner/hygiene/preview")
    def owner_hygiene_preview(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return {
            "preview": True,
            "dispatched": False,
            "mutated": False,
            "all_history_certified": False,
            "secrets_absent_claim": False,
            "scope": [
                "tracked working tree",
                "pending diff",
                "history only where an authorized scan is later run",
            ],
            "explanation": (
                "Preview only. This plan does not scan history and does not claim that no secret is exposed."
            ),
        }

    @app.post("/owner/hygiene/plan")
    def owner_hygiene_plan(req: HygienePlanRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        if ".." in req.finding_path.replace("\\", "/").split("/"):
            raise HTTPException(403, "finding_path_rejected")
        plan_id = f"hyg_{uuid.uuid4().hex[:10]}"
        record = {
            "plan_id": plan_id,
            "finding_path": req.finding_path,
            "status": "planned",
            "rewrite_started": False,
            "force_push": False,
            "owner_review_required": True,
            "advice": "revoke and rotate the exposed credential",
        }
        hygiene_plans[plan_id] = record
        _save_encrypted_items(hygiene_plan_path, list(hygiene_plans.values()))
        return dict(record)

    @app.post("/owner/hygiene/plan/{plan_id}/stop")
    def owner_hygiene_stop(plan_id: str, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        record = hygiene_plans.get(plan_id)
        if record is None:
            raise HTTPException(404, "hygiene_plan_not_found")
        record["status"] = "stopped"
        record["rewrite_started"] = False
        record["force_push"] = False
        _save_encrypted_items(hygiene_plan_path, list(hygiene_plans.values()))
        return {
            "plan_id": plan_id,
            "status": "stopped",
            "rewrite_started": False,
            "force_push": False,
            "finding_path": record["finding_path"],
        }

    @app.post("/owner/hygiene/plan/{plan_id}/resume")
    def owner_hygiene_resume(plan_id: str, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        record = hygiene_plans.get(plan_id)
        if record is None:
            raise HTTPException(404, "hygiene_plan_not_found")
        if record.get("status") != "stopped":
            raise HTTPException(409, "hygiene_plan_not_stopped")
        record["status"] = "owner_review"
        record["rewrite_started"] = False
        record["force_push"] = False
        _save_encrypted_items(hygiene_plan_path, list(hygiene_plans.values()))
        return {
            "plan_id": plan_id,
            "status": "owner_review",
            "finding_path": record["finding_path"],
            "advice": record["advice"],
            "rewrite_started": False,
            "force_push": False,
            "owner_review_required": True,
        }

    @app.post("/owner/hygiene/rewrite")
    def owner_hygiene_rewrite(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        raise HTTPException(403, "history_rewrite_not_authorized")

    @app.get("/owner/catalog")
    def owner_get_catalog(request: Request) -> list[dict[str, Any]]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return runtime.providers.owner_catalog()

    @app.get("/owner/adapters")
    def owner_adapter_contracts(request: Request) -> list[dict[str, Any]]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return runtime.providers.adapter_contracts()

    @app.post("/owner/catalog/refresh")
    def owner_refresh_catalog(
        request: Request, req: CatalogRefreshRequest | None = None
    ) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        if req is None:
            return runtime.providers.refresh_catalog()
        try:
            return runtime.providers.apply_discovery_snapshot(
                endpoint=req.endpoint,
                max_models=req.max_models,
                discovered=[item.model_dump() for item in req.discovered],
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.patch("/owner/providers/{provider_id}")
    def owner_toggle_provider(
        provider_id: str, req: CatalogToggleRequest, request: Request
    ) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.set_provider_enabled(provider_id, req.enabled)
        except KeyError as exc:
            raise HTTPException(404, "provider_not_found") from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.patch("/owner/catalog/categories/{category}")
    def owner_toggle_category(
        category: str, req: CatalogToggleRequest, request: Request
    ) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.set_category_enabled(category, req.enabled)
        except KeyError as exc:
            raise HTTPException(404, "category_not_found") from exc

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
        summary = runtime.providers.usage_summary()
        summary["search"] = runtime.research.search_usage()
        return summary

    @app.get("/owner/fallback-order")
    def owner_fallback_order(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return {"fallback_order": list(runtime.providers.fallback_order)}

    @app.patch("/owner/fallback-order")
    def owner_set_fallback_order(req: FallbackOrderRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.set_fallback_order(req.model_ids)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.patch("/owner/budget")
    def owner_update_budget(req: BudgetUpdateRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            summary = runtime.providers.update_budget(
                monthly_limit_usd=req.monthly_limit_usd,
                per_task_limit_usd=req.per_task_limit_usd,
                alert_threshold_pct=req.alert_threshold_pct,
                hard_stop=req.hard_stop,
                preview_threshold_usd=req.preview_threshold_usd,
                daily_limit_usd=req.daily_limit_usd,
                paid_fallback_authorized=req.paid_fallback_authorized,
            )
            if req.search_call_limit is not None:
                runtime.research.set_search_call_limit(req.search_call_limit)
            summary["search"] = runtime.research.search_usage()
            return summary
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/owner/spend/reserve")
    def owner_reserve_spend(req: SpendPreviewRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.reserve_spend(model_id=req.model_id, tokens=req.tokens)
        except KeyError as exc:
            raise HTTPException(404, "model_not_found") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/owner/spend/reserve/{reservation_id}/cancel")
    def owner_cancel_spend_reservation(reservation_id: str, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.cancel_reservation(reservation_id)
        except KeyError as exc:
            raise HTTPException(404, "reservation_not_found") from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/owner/spend/reserve/{reservation_id}/complete")
    def owner_complete_spend(
        reservation_id: str, req: SpendCompleteRequest, request: Request
    ) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            return runtime.providers.complete_reservation(
                reservation_id,
                actual_tokens=req.actual_tokens,
                input_tokens=req.input_tokens,
                output_tokens=req.output_tokens,
                cache_tokens=req.cache_tokens,
                tool_tokens=req.tool_tokens,
            )
        except KeyError as exc:
            raise HTTPException(404, "reservation_not_found") from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/providers/paid-dispatch")
    def providers_paid_dispatch(req: SpendPreviewRequest) -> dict[str, Any]:
        try:
            return runtime.providers.dispatch_paid(req.model_id)
        except KeyError as exc:
            raise HTTPException(404, "model_not_found") from exc

    @app.get("/owner/spend/fallback")
    def owner_paid_fallback(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return runtime.providers.paid_fallback_allowed()

    @app.post("/owner/spend/preview")
    def owner_spend_preview(req: SpendPreviewRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        try:
            return runtime.providers.preview_spend(model_id=req.model_id, tokens=req.tokens)
        except KeyError as exc:
            raise HTTPException(404, "model_not_found") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/owner/spend/preview/{preview_id}/cancel")
    def owner_cancel_spend_preview(preview_id: str, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        try:
            return runtime.providers.cancel_spend_preview(preview_id)
        except KeyError as exc:
            raise HTTPException(404, "preview_not_found") from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.get("/owner/incidents")
    def owner_list_incidents(request: Request) -> dict[str, Any]:
        app.state.require_owner(request)
        if not app.state.incident_ok:
            raise HTTPException(503, "incident_recovery_required")
        return {"items": list(app.state.incidents)}

    @app.get("/owner/audit")
    def owner_audit(request: Request, limit: int = Query(100, ge=1, le=500)) -> dict[str, Any]:
        info = app.state.require_owner(request, require_fresh_reauth=False)
        return {
            "vault_events": runtime.vault.admin_audit(actor_role=info["role"], limit=limit),
            "auth_failures": list(app.state.auth_failures)[-50:],
        }

    @app.get("/owner/dependencies")
    def owner_dependencies(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return {
            "scan_status": "not_run",
            "absolute_safety": False,
            "findings": [],
            "remediation_status": "open",
            "note": "No advisory scan was run on this runner.",
        }

    # -----------------------------------------------------------------------
    # Grounded Live Research, Document Analysis, Verified Artifacts & Code
    # -----------------------------------------------------------------------
    @app.get("/research/providers")
    def research_providers() -> dict[str, Any]:
        return provider_capabilities(runtime.vault)

    @app.post("/research/fetch-url")
    def research_fetch_url(req: FetchUrlRequest) -> dict[str, Any]:
        try:
            return runtime.retriever.fetch(req.url, max_bytes_override=req.max_bytes)
        except ResearchSecurityError as exc:
            raise HTTPException(403, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/tutor")
    def api_tutor(req: TutorRequest, request: Request) -> dict[str, Any]:
        classified = classify_tutor_request(req.text)
        if classified is None:
            raise HTTPException(422, "tutor_request_unclear")
        if req.research_id:
            try:
                record = runtime.research.get(req.research_id, account_id=req_account(request))
            except KeyError as exc:
                raise HTTPException(404, "research_not_found") from exc
            except PermissionError as exc:
                raise HTTPException(403, "forbidden") from exc
            cited = []
            for item in list(record.get("citations") or []) + list(record.get("evidence") or []):
                url = str(item.get("url") or "")
                if not url.startswith("https://") or item.get("quarantined"):
                    continue
                if item.get("retrieved_at") or item.get("retrieval_status") in {"retrieved", "opened"}:
                    cited.append(url)
            classified["citations"] = list(dict.fromkeys(cited))
        return tutor_reply(classified)

    @app.post("/tutor/review")
    def api_tutor_review(req: TutorReviewRequest) -> dict[str, Any]:
        return review_subjects(req.subjects)

    @app.post("/research/compare")
    def research_compare(req: CompareOptionsRequest, request: Request) -> dict[str, Any]:
        if req.research_id:
            acct = req_account(request)
            try:
                record = runtime.research.get(req.research_id, account_id=acct)
            except KeyError as exc:
                raise HTTPException(404, "research_not_found") from exc
            facts = extract_retrieved_price_facts(list(record.get("evidence") or []))
            if not facts:
                return {
                    "options": [],
                    "unknowns": ["No retrieved price fact was available"],
                    "mismatches": [],
                    "conditional_only": True,
                    "lowest_known_option": None,
                    "recommendation": "Conditional comparison only: no retrieved price fact was available.",
                    "side_effect": "none_advice_only",
                    "purchase_executed": False,
                    "fact_basis": "retrieved",
                    "criteria": ["list_price", "currency", "region", "unit", "as_of"],
                    "citations": [],
                    "marketing_ignored": True,
                }
            compared = compare_options(facts, region=req.region, target_unit=req.target_unit)
            compared["fact_basis"] = "retrieved"
            compared["criteria"] = ["list_price", "currency", "region", "unit", "as_of"]
            compared["citations"] = [fact["source_url"] for fact in facts if fact.get("source_url")]
            compared["marketing_ignored"] = True
            return compared
        if not req.options:
            raise HTTPException(422, "comparison_options_required")
        compared = compare_options(req.options, region=req.region, target_unit=req.target_unit)
        compared["fact_basis"] = "supplied"
        return compared

    @app.post("/research/preview")
    def research_preview(req: ResearchQueryRequest, request: Request) -> dict[str, Any]:
        req_account(request)
        try:
            return runtime.research.preview(
                query=req.query,
                freshness_days=req.freshness_days,
                limit=req.limit,
                preset=req.preset,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/research/query")
    def research_query(req: ResearchQueryRequest, request: Request) -> dict[str, Any]:
        _require_running()
        acct = req_account(request)
        try:
            return runtime.research.query(
                account_id=acct,
                query=req.query,
                domain_filter=req.domain_filter,
                freshness_days=req.freshness_days,
                limit=req.limit,
                preset=req.preset,
                test_fixture=req.test_fixture,
                target_url=req.target_url,
                proposed_answer=req.proposed_answer,
                force_refresh=req.force_refresh,
                preferred_provider=req.preferred_provider,
                require_general_search=req.require_general_search,
                locale=req.locale,
                page=req.page,
                cancel=req.cancel,
                halt_after_sources=req.halt_after_sources,
            )
        except ResearchSecurityError as exc:
            raise HTTPException(403, str(exc)) from exc
        except ValueError as exc:
            status = 503 if str(exc) == "research_checkpoint_invalid" else 422
            raise HTTPException(status, str(exc)) from exc

    # -----------------------------------------------------------------------
    # Authorized Metadata-Only File Listing & Transactional Bulk Rename/Move
    # -----------------------------------------------------------------------
    def _authorized_files_root(request: Request):
        account = hashlib.sha256(req_account(request).encode()).hexdigest()
        parent = runtime.config.data_dir / "file_grants"
        root = parent / account
        for directory in (parent, root):
            if directory.is_symlink():
                raise HTTPException(403, "invalid_file_grant")
            directory.mkdir(mode=0o700, exist_ok=True)
        return root

    @app.get("/files/list")
    def api_list_authorized_files(
        request: Request,
        pattern: str = Query("*", max_length=64),
        max_items: int = Query(200, ge=1, le=500),
    ) -> dict[str, Any]:
        root = _authorized_files_root(request)
        listed = list_authorized_files(root, pattern=pattern, max_items=max_items)
        runtime.audit.record(
            session_id="files",
            device=getattr(request.state, "device_id", "owner"),
            account_id=req_account(request),
            action_type="files.list",
            summary="Authorized file list returned metadata only",
            verdict=PolicyVerdict.ALLOW,
            risk_level=RiskLevel.LOW,
            rule_id="files.read_scope",
            outcome=AuditOutcome.EXECUTED,
            reason="metadata_only_grant_list",
            metadata={
                "pattern": pattern,
                "count": listed["count"],
                "relpaths": [item["relpath"] for item in listed["items"]],
                "metadata_only": True,
                "skipped_sensitive": listed["skipped_sensitive"],
                "root_label": listed["root_label"],
            },
            persist_metadata=True,
        )
        return listed

    @app.get("/files/resolve")
    def api_resolve_file(request: Request, file_id: str = Query(min_length=3, max_length=40)) -> dict[str, Any]:
        try:
            rel = resolve_file_id(_authorized_files_root(request), file_id)
        except FileOperationError as exc:
            raise HTTPException(404, str(exc)) from exc
        return {"file_id": file_id, "relpath": rel}

    @app.post("/files/bulk/preview")
    def api_files_bulk_preview(req: BulkFilePreviewRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.file_ops.preview_bulk(
                _authorized_files_root(request),
                account_id=req_account(request),
                operations=req.operations,
            )
        except FileSecurityError as exc:
            raise HTTPException(403, str(exc)) from exc
        except FileOperationError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/files/bulk/cancel")
    def api_files_bulk_cancel(req: BulkFileCancelRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.file_ops.cancel_bulk(account_id=req_account(request), plan_id=req.plan_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except FileOperationError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/files/bulk/revise")
    def api_files_bulk_revise(req: BulkFileReviseRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.file_ops.revise_bulk(
                _authorized_files_root(request),
                account_id=req_account(request),
                plan_id=req.plan_id,
                destination=req.destination,
            )
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except FileOperationError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/files/bulk/execute")
    def api_files_bulk_execute(req: BulkFileExecuteRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.file_ops.execute_bulk(
                _authorized_files_root(request),
                account_id=req_account(request),
                plan_id=req.plan_id,
                approval_id=req.approval_id,
                expected_payload_hash=req.payload_hash,
            )
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except (PermissionError, FileSecurityError) as exc:
            raise HTTPException(403, str(exc)) from exc
        except FileOperationError as exc:
            detail = str(exc)
            if detail.startswith(("rolled_back:", "recovery_required:")):
                parts = dict(
                    item.split("=", 1) for item in detail.split(":")[1:] if "=" in item
                )
                raise HTTPException(
                    409,
                    {
                        "status": detail.split(":", 1)[0],
                        "batch": parts.get("batch"),
                        "staged": int(parts.get("staged") or 0),
                        "placed": int(parts.get("placed") or 0),
                        "unresolved": parts.get("unresolved") or "",
                        "detail": detail,
                    },
                ) from exc
            raise HTTPException(409, detail) from exc

    @app.post("/files/bulk/recover")
    def recover_files(request: Request) -> dict[str,int]:
        try:
            count = runtime.file_ops.recover_interrupted(
                _authorized_files_root(request), account_id=req_account(request)
            )
            return {"restored_count": count}
        except FileSecurityError as exc:
            raise HTTPException(403, str(exc)) from exc
        except (OSError, FileOperationError) as exc:
            raise HTTPException(409, "recovery_conflict") from exc

    @app.post("/files/bulk/rollback/preview")
    def api_files_bulk_rollback_preview(
        req: BulkFileRollbackRequest, request: Request
    ) -> dict[str, Any]:
        try:
            return runtime.file_ops.preview_rollback(
                _authorized_files_root(request),
                account_id=req_account(request),
                batch_id=req.batch_id,
            )
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except (PermissionError, FileSecurityError) as exc:
            raise HTTPException(403, str(exc)) from exc
        except FileOperationError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/files/bulk/rollback")
    def api_files_bulk_rollback(req: BulkFileRollbackRequest, request: Request) -> dict[str, Any]:
        if not req.confirmed:
            raise HTTPException(409, "rollback_confirmation_required")
        try:
            return runtime.file_ops.rollback_bulk(
                _authorized_files_root(request),
                account_id=req_account(request),
                batch_id=req.batch_id,
                max_operations=req.max_operations,
            )
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except (PermissionError, FileSecurityError) as exc:
            raise HTTPException(403, str(exc)) from exc
        except FileOperationError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/research/{research_id}/sources")
    def research_update_sources(
        research_id: str, req: UpdateResearchSourcesRequest, request: Request
    ) -> dict[str, Any]:
        acct = req_account(request)
        try:
            return runtime.research.update_sources(
                research_id,
                account_id=acct,
                pin_ids=req.pin_ids,
                exclude_ids=req.exclude_ids,
            )
        except KeyError as exc:
            raise HTTPException(404, "research_not_found") from exc
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc

    @app.get("/research/{research_id}/revisions")
    def get_research_revisions(research_id: str, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            revisions = runtime.research.revisions(research_id, account_id=acct)
        except KeyError as exc:
            raise HTTPException(404, "research_not_found") from exc
        return {
            "research_id": research_id,
            "revisions": [
                {
                    "revision_id": item.get("revision_id"),
                    "answer": item.get("answer"),
                    "evidence_source_ids": [
                        evidence.get("source_id") for evidence in item.get("evidence") or []
                    ],
                }
                for item in revisions
            ],
        }

    @app.get("/owner/research/previews")
    def owner_get_research_previews(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=False)
        return runtime.research.preview_privacy()

    @app.patch("/owner/research/previews")
    def owner_set_research_previews(req: ResearchPreviewRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        return runtime.research.set_hide_private_previews(req.hide_private_previews)

    @app.get("/research/{research_id}/dashboard")
    def get_research_dashboard(research_id: str, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            return runtime.research.dashboard(research_id, account_id=acct)
        except KeyError as exc:
            raise HTTPException(404, "research_not_found") from exc

    @app.get("/research/{research_id}")
    def get_research(research_id: str, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            return runtime.research.get(research_id, account_id=acct)
        except KeyError as exc:
            raise HTTPException(404, "research_not_found") from exc
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc

    @app.delete("/research/{research_id}")
    def delete_research(research_id: str, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            return runtime.research.delete(research_id, account_id=acct)
        except KeyError as exc:
            raise HTTPException(404, "research_not_found") from exc

    @app.post("/research/{research_id}/resume")
    def resume_research(research_id: str, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            return runtime.research.resume(research_id, account_id=acct)
        except KeyError as exc:
            raise HTTPException(404, "research_not_found") from exc
        except ValueError as exc:
            status = 503 if str(exc) == "research_checkpoint_invalid" else 409
            raise HTTPException(status, str(exc)) from exc

    @app.post("/research/{research_id}/cancel")
    def cancel_research(research_id: str, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            return runtime.research.cancel(research_id, account_id=acct)
        except KeyError as exc:
            raise HTTPException(404, "research_not_found") from exc
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc

    @app.post("/artifacts/analyze")
    def api_analyze_document(req: AnalyzeDocumentRequest) -> dict[str, Any]:
        try:
            result = analyze_document(req.filename, req.content)
            result["bounded"] = True
            return result
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/artifacts/generate")
    def api_generate_artifact(req: GenerateArtifactRequest, request: Request) -> dict[str, Any]:
        _reject_if_storage_full(len(req.content.encode("utf-8")))
        try:
            created = generate_artifact(
                runtime.tools.sandbox_for_account(req_account(request)),
                relative_path=req.relative_path,
                title=req.title,
                content=req.content,
                fmt=req.format,
                overwrite=req.overwrite,
            )
            if req.research_id:
                record = runtime.research.get(req.research_id, account_id=req_account(request))
                created["research_id"] = record["research_id"]
                created["retrieved_at"] = record.get("retrieved_at")
                created["citation_urls"] = [item["url"] for item in record.get("citations") or []]
                created["citations"] = [
                    {
                        "source_id": item.get("source_id"),
                        "url": item.get("url"),
                        "quote": str(item.get("quote") or "")[:240],
                    }
                    for item in record.get("citations") or []
                ]
                created["evidence_refs"] = [
                    {
                        "source_id": item.get("source_id"),
                        "url": item.get("url"),
                        "content_hash": item.get("content_hash"),
                    }
                    for item in record.get("evidence") or []
                ]
                created["provenance"] = "research_record"
            return created
        except SandboxViolationError as exc:
            raise HTTPException(403, str(exc)) from exc
        except (OSError, TimeoutError) as exc:
            raise HTTPException(503, "storage_unavailable") from exc
        except KeyError as exc:
            raise HTTPException(404, "research_not_found") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/code/inspect")
    def api_inspect_code(req: CodeInspectRequest, request: Request) -> dict[str, Any]:
        try:
            return inspect_scoped_project(
                runtime.tools.sandbox_for_account(req_account(request)),
                project_name=req.project_name,
                action=req.action,
                relative_file=req.relative_file,
                proposed_patch=req.proposed_patch,
                stack_trace=req.stack_trace,
                test_output=req.test_output,
                expected_behavior=req.expected_behavior,
            )
        except (SandboxViolationError, PermissionError) as exc:
            raise HTTPException(403, str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    # -----------------------------------------------------------------------
    # Beast-Class Universal Skills, Data Analysis, Real Exporters & Durability
    # -----------------------------------------------------------------------
    @app.get("/skills")
    def api_list_skills() -> list[dict[str, Any]]:
        caps = provider_capabilities(runtime.vault)
        return runtime.skills.list_skills(search_configured=caps["general_web_search_enabled"])

    @app.post("/skills/validate")
    def api_validate_skill(manifest: dict[str, Any], request: Request) -> dict[str, Any]:
        try:
            checked = validate_manifest(manifest)
            registered = False
            role = getattr(request.state, "role", "")
            if role == "owner" and manifest.get("register") is True:
                checked = runtime.skills.register_raw(manifest)
                registered = True
            return {"valid": True, "registered": registered, "skill": checked.to_dict()}
        except SkillValidationError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/data/analyze")
    def api_data_analyze(req: DataAnalyzeRequest, request: Request) -> dict[str, Any]:
        try:
            result = analyze_csv(req.content, group_by=req.group_by, value_col=req.value_col)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        analysis_id = f"an_{uuid.uuid4().hex[:10]}"
        result["analysis_id"] = analysis_id
        result["account_id"] = req_account(request)
        runtime.analyses[analysis_id] = result
        return result

    @app.get("/data/analyses/{analysis_id}")
    def api_get_analysis(analysis_id: str, request: Request) -> dict[str, Any]:
        record = runtime.analyses.get(analysis_id)
        if not record or record.get("account_id") != req_account(request):
            raise HTTPException(404, "analysis_not_found")
        return record

    @app.post("/data/chart")
    def api_data_chart(req: DataChartRequest) -> dict[str, Any]:
        try:
            return generate_svg_chart(title=req.title, labels=req.labels, values=req.values, unit=req.unit)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    def _save_workflows() -> None:
        if not app.state.workflow_ok:
            raise HTTPException(503, "workflow_recovery_required")
        runtime.workflows.save(app.state.workflow_records)

    def _redact_brief_text(text: str) -> str:
        return re.sub(
            r"sk-[A-Za-z0-9_\-]{8,}|AIza[A-Za-z0-9_\-]{10,}|Bearer\s+\S{12,}",
            "[redacted]",
            text or "",
        )

    def _brief_sections(record: dict[str, Any]) -> list[dict[str, str]]:
        rows = ["Source|Claim"]
        for item in record.get("evidence_rows") or []:
            title = _redact_brief_text(str(item.get("title") or "Source")).replace("|", "/")
            claim = _redact_brief_text(str(item.get("snippet") or "")).replace("|", "/")
            rows.append(f"{title}|{claim[:120]}")
        sources = "\n".join(record.get("citations") or []) or "No source URL was retained."
        return [
            {"heading": "Answer", "body": _redact_brief_text(record.get("answer") or "No cited answer.")},
            {"heading": "Table", "body": "\n".join(rows)},
            {"heading": "Sources", "body": sources},
        ]

    def _run_brief(record: dict[str, Any], *, test_fixture: str | None, halt_after_research: bool) -> dict[str, Any]:
        account = record["account_id"]
        if not record.get("research_complete"):
            record["research_calls"] = int(record.get("research_calls") or 0) + 1
            result = runtime.research.query(
                account_id=account,
                query=record["query"],
                test_fixture=test_fixture,
                force_refresh=True,
            )
            record["research_status"] = result.get("status")
            if result.get("status") != "completed":
                record["status"] = "interrupted"
                record["network_stopped"] = True
                record["artifact"] = None
                _save_workflows()
                return dict(record)
            citations = [
                item.get("url")
                for item in result.get("evidence") or []
                if item.get("url")
            ]
            record["citations"] = citations
            record["answer"] = (result.get("answer") or {}).get("text") or ""
            record["evidence_rows"] = [
                {
                    "title": str(item.get("title") or "Source"),
                    "snippet": str(item.get("snippet") or ""),
                    "url": str(item.get("url") or ""),
                }
                for item in result.get("evidence") or []
                if not item.get("quarantined")
            ]
            record["research_complete"] = True
            record["network_stopped"] = False
        if halt_after_research:
            record["status"] = "interrupted"
            record["network_stopped"] = True
            _save_workflows()
            return dict(record)
        if record.get("export_count"):
            record["status"] = "completed"
            _save_workflows()
            return dict(record)
        if not runtime.memory.permission_granted("files.sandbox", account):
            raise HTTPException(403, "permission_required")
        sandbox = runtime.tools.sandbox_for_account(account)
        cancel_key = (account, record["relative_path"])
        if record.get("halt_during_render"):
            runtime.export_cancels.add(cancel_key)

        def cancelled() -> bool:
            return cancel_key in runtime.export_cancels

        try:
            exported = export_pdf(
                sandbox,
                relative_path=record["relative_path"],
                title="Research brief",
                sections=_brief_sections(record),
                citations=_redact_brief_text("\n".join(record.get("citations") or [])).splitlines(),
                cancel_check=cancelled,
            )
        except ValueError as exc:
            runtime.export_cancels.discard(cancel_key)
            if str(exc) == "export_cancelled":
                record["status"] = "interrupted"
                record["artifact"] = None
                record["export_count"] = 0
                record["render_stopped"] = True
                _save_workflows()
                return dict(record)
            raise
        runtime.export_cancels.discard(cancel_key)
        record["artifact"] = exported
        record["export_count"] = 1
        record["status"] = "completed"
        record["network_stopped"] = False
        record["render_stopped"] = False
        _save_workflows()
        return dict(record)

    @app.post("/workflows/brief/preview")
    def api_preview_brief(req: WorkflowBriefRequest, request: Request) -> dict[str, Any]:
        req_account(request)
        return {
            "dispatched": False,
            "written": False,
            "query": req.query,
            "relative_path": req.relative_path,
            "sections": ["Answer", "Table", "Sources"],
            "explanation": "Preview only. No research PDF was written and page geometry is not claimed.",
        }

    @app.post("/workflows/brief")
    def api_start_brief(req: WorkflowBriefRequest, request: Request) -> dict[str, Any]:
        if not app.state.workflow_ok:
            raise HTTPException(503, "workflow_recovery_required")
        workflow_id = "wf_" + uuid.uuid4().hex[:16]
        record = {
            "workflow_id": workflow_id,
            "account_id": req_account(request),
            "query": req.query,
            "relative_path": req.relative_path,
            "status": "started",
            "research_complete": False,
            "research_calls": 0,
            "export_count": 0,
            "citations": [],
            "answer": "",
            "evidence_rows": [],
            "artifact": None,
            "network_stopped": False,
            "halt_during_render": req.halt_during_render,
            "render_stopped": False,
        }
        app.state.workflow_records[workflow_id] = record
        return _run_brief(
            record,
            test_fixture=req.test_fixture,
            halt_after_research=req.halt_after_research,
        )

    @app.post("/workflows/brief/resume")
    def api_resume_brief(req: WorkflowResumeRequest, request: Request) -> dict[str, Any]:
        if not app.state.workflow_ok:
            raise HTTPException(503, "workflow_recovery_required")
        record = app.state.workflow_records.get(req.workflow_id)
        if record is None or record.get("account_id") != req_account(request):
            raise HTTPException(404, "workflow_not_found")
        if record.get("status") == "completed":
            return dict(record)
        record["halt_during_render"] = False
        return _run_brief(record, test_fixture=req.test_fixture, halt_after_research=False)

    def _sheet_rows(content: str) -> tuple[list[str], list[list[str]]]:
        import csv
        import io

        parsed = list(csv.reader(io.StringIO(content)))
        if not parsed:
            raise ValueError("csv_empty")
        headers = [cell.strip() for cell in parsed[0]]
        rows = [[cell.strip() for cell in row] for row in parsed[1:]]
        return headers, rows

    def _run_sheet(record: dict[str, Any]) -> dict[str, Any]:
        account = record["account_id"]
        if not record.get("analysis_complete"):
            analysis = analyze_csv(record["content"])
            headers, rows = _sheet_rows(record["content"])
            record["analysis"] = {
                "row_count": analysis.get("row_count"),
                "missing_counts": analysis.get("missing_counts"),
                "summaries": analysis.get("summaries"),
                "warnings": analysis.get("warnings"),
            }
            record["headers"] = headers
            record["rows"] = rows
            record["analysis_calls"] = int(record.get("analysis_calls") or 0) + 1
            record["analysis_complete"] = True
        if record.get("halt_before_write"):
            record["status"] = "analyzed"
            record["artifact"] = None
            record["export_count"] = 0
            _save_workflows()
            return dict(record)
        if record.get("export_count"):
            record["status"] = "completed"
            _save_workflows()
            return dict(record)
        if not runtime.memory.permission_granted("files.sandbox", account):
            raise HTTPException(403, "permission_required")
        sandbox = runtime.tools.sandbox_for_account(account)
        try:
            exported = export_xlsx(
                sandbox,
                relative_path=record["relative_path"],
                sheet_name="Totals",
                headers=record["headers"],
                rows=record["rows"],
            )
        except ValueError:
            record["status"] = "failed"
            record["artifact"] = None
            record["export_count"] = 0
            _save_workflows()
            raise
        record["artifact"] = exported
        record["export_count"] = 1
        record["status"] = "completed"
        _save_workflows()
        return dict(record)

    @app.post("/workflows/sheet/preview")
    def api_preview_sheet(req: WorkflowSheetRequest, request: Request) -> dict[str, Any]:
        req_account(request)
        return {
            "dispatched": False,
            "written": False,
            "relative_path": req.relative_path,
            "explanation": "Preview only. No workbook was written and totals are not claimed.",
        }

    @app.post("/workflows/sheet")
    def api_start_sheet(req: WorkflowSheetRequest, request: Request) -> dict[str, Any]:
        if not app.state.workflow_ok:
            raise HTTPException(503, "workflow_recovery_required")
        workflow_id = "wf_" + uuid.uuid4().hex[:16]
        record = {
            "workflow_id": workflow_id,
            "account_id": req_account(request),
            "kind": "sheet",
            "content": req.content,
            "relative_path": req.relative_path,
            "halt_before_write": req.halt_before_write,
            "analysis_complete": False,
            "analysis_calls": 0,
            "export_count": 0,
            "artifact": None,
            "status": "started",
        }
        app.state.workflow_records[workflow_id] = record
        try:
            return _run_sheet(record)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/workflows/sheet/resume")
    def api_resume_sheet(req: WorkflowSheetResumeRequest, request: Request) -> dict[str, Any]:
        if not app.state.workflow_ok:
            raise HTTPException(503, "workflow_recovery_required")
        record = app.state.workflow_records.get(req.workflow_id)
        if record is None or record.get("account_id") != req_account(request):
            raise HTTPException(404, "workflow_not_found")
        if record.get("kind") != "sheet":
            raise HTTPException(404, "workflow_not_found")
        if record.get("status") == "completed":
            return dict(record)
        record["halt_before_write"] = False
        try:
            return _run_sheet(record)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    def _run_chart(record: dict[str, Any]) -> dict[str, Any]:
        account = record["account_id"]
        if record.get("format") == "pptx":
            raise ValueError("pptx_unsupported")
        claim_numbers = re.findall(r"\d+(?:\.\d+)?", record.get("claim") or "")
        allowed = {str(int(value)) if float(value).is_integer() else str(value) for value in record["values"]}
        allowed.update(str(value) for value in record["values"])
        if any(number not in allowed for number in claim_numbers):
            raise ValueError("unsupported_chart_claim")
        if not record.get("chart_complete"):
            chart = generate_svg_chart(
                title=record["title"],
                labels=record["labels"],
                values=record["values"],
            )
            record["chart"] = chart
            record["chart_calls"] = int(record.get("chart_calls") or 0) + 1
            record["chart_complete"] = True
        if record.get("halt_after_chart"):
            record["status"] = "charted"
            record["artifact"] = None
            record["export_count"] = 0
            _save_workflows()
            return dict(record)
        if record.get("export_count"):
            record["status"] = "completed"
            _save_workflows()
            return dict(record)
        if not runtime.memory.permission_granted("files.sandbox", account):
            raise HTTPException(403, "permission_required")
        sandbox = runtime.tools.sandbox_for_account(account)
        chart_values = {
            label: value for label, value in zip(record["labels"], record["values"], strict=True)
        }
        bullets = [record["bullet"]] if record.get("bullet") else [
            f"{label} {value:g}" for label, value in chart_values.items()
        ]
        exported = export_slides_html(
            sandbox,
            relative_path=record["relative_path"],
            title=record["title"],
            slides=[
                {
                    "title": "Measured series",
                    "bullets": bullets,
                    "chart": record["chart"]["svg"],
                    "chart_label": "Measured series values",
                    "chart_values": chart_values,
                    "figure_kind": "measured",
                    "citation": "synthetic series",
                }
            ],
        )
        record["artifact"] = exported
        record["export_count"] = 1
        record["status"] = "completed"
        _save_workflows()
        return dict(record)

    @app.post("/workflows/chart/preview")
    def api_preview_chart(req: WorkflowChartRequest, request: Request) -> dict[str, Any]:
        req_account(request)
        return {
            "dispatched": False,
            "written": False,
            "format": "slides_html",
            "explanation": "Preview only. No chart or slide file was written.",
        }

    @app.post("/workflows/chart")
    def api_start_chart(req: WorkflowChartRequest, request: Request) -> dict[str, Any]:
        if not app.state.workflow_ok:
            raise HTTPException(503, "workflow_recovery_required")
        if len(req.labels) != len(req.values):
            raise HTTPException(422, "labels_and_values_must_match")
        workflow_id = "wf_" + uuid.uuid4().hex[:16]
        record = {
            "workflow_id": workflow_id,
            "account_id": req_account(request),
            "kind": "chart",
            "relative_path": req.relative_path,
            "title": req.title,
            "labels": req.labels,
            "values": req.values,
            "claim": req.claim,
            "bullet": req.bullet,
            "format": req.format.strip().lower(),
            "halt_after_chart": req.halt_after_chart,
            "chart_complete": False,
            "chart_calls": 0,
            "export_count": 0,
            "artifact": None,
            "status": "started",
        }
        app.state.workflow_records[workflow_id] = record
        try:
            return _run_chart(record)
        except ValueError as exc:
            if str(exc) == "pptx_unsupported":
                raise HTTPException(
                    422,
                    "Unsupported export format 'pptx'. No authorized provider configured; zero fake files generated.",
                ) from exc
            raise HTTPException(422, str(exc)) from exc

    @app.post("/workflows/chart/resume")
    def api_resume_chart(req: WorkflowChartResumeRequest, request: Request) -> dict[str, Any]:
        if not app.state.workflow_ok:
            raise HTTPException(503, "workflow_recovery_required")
        record = app.state.workflow_records.get(req.workflow_id)
        if record is None or record.get("account_id") != req_account(request) or record.get("kind") != "chart":
            raise HTTPException(404, "workflow_not_found")
        if record.get("status") == "completed":
            return dict(record)
        record["halt_after_chart"] = False
        try:
            return _run_chart(record)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    def _run_multilingual(record: dict[str, Any]) -> dict[str, Any]:
        if record.get("font_url"):
            raise ValueError("font_source_unverified")
        if record.get("format") not in {"", "md", "markdown"}:
            raise ValueError("shaping_not_implemented")
        if not record.get("fonts_checked"):
            assets = bundled_font_assets()
            record["font_assets"] = assets
            record["font_load_calls"] = int(record.get("font_load_calls") or 0) + 1
            record["fonts_checked"] = True
        if record.get("halt_during_font_load"):
            record["status"] = "fonts_checked"
            record["artifact"] = None
            record["export_count"] = 0
            _save_workflows()
            return dict(record)
        if record.get("export_count"):
            record["status"] = "completed" if not record.get("fallback") else "fallback"
            _save_workflows()
            return dict(record)
        account = record["account_id"]
        if not runtime.memory.permission_granted("files.sandbox", account):
            raise HTTPException(403, "permission_required")
        saved = record.get("font_assets") or {}
        current = bundled_font_assets()
        if [item["sha256"] for item in saved.get("fonts") or []] != [
            item["sha256"] for item in current["fonts"]
        ]:
            raise ValueError("font_checkpoint_mismatch")
        sandbox = runtime.tools.sandbox_for_account(account)
        exported = export_multilingual_markdown(
            sandbox,
            relative_path=record["relative_path"],
            title=record["title"],
            text=record["text"],
            font_assets=current,
        )
        record["artifact"] = exported
        record["export_count"] = 1
        record["fallback"] = exported["fallback"]
        record["status"] = "fallback" if exported["fallback"] else "completed"
        _save_workflows()
        return dict(record)

    @app.post("/workflows/multilingual/preview")
    def api_preview_multilingual(req: WorkflowMultilingualRequest, request: Request) -> dict[str, Any]:
        req_account(request)
        return {
            "dispatched": False,
            "written": False,
            "format": "md",
            "shaping_claimed": False,
            "pdf_written": False,
            "relative_path": req.relative_path,
            "explanation": (
                "Preview only. Complex-script shaping is not implemented, "
                "so the planned output is labeled UTF-8 Markdown. No file was written."
            ),
        }

    @app.post("/workflows/multilingual")
    def api_start_multilingual(req: WorkflowMultilingualRequest, request: Request) -> dict[str, Any]:
        if not app.state.workflow_ok:
            raise HTTPException(503, "workflow_recovery_required")
        workflow_id = "wf_" + uuid.uuid4().hex[:16]
        record = {
            "workflow_id": workflow_id,
            "account_id": req_account(request),
            "kind": "multilingual",
            "relative_path": req.relative_path,
            "title": req.title,
            "text": req.text,
            "format": req.format.strip().lower(),
            "font_url": req.font_url.strip(),
            "halt_during_font_load": req.halt_during_font_load,
            "fonts_checked": False,
            "font_load_calls": 0,
            "export_count": 0,
            "artifact": None,
            "status": "started",
        }
        app.state.workflow_records[workflow_id] = record
        try:
            return _run_multilingual(record)
        except ValueError as exc:
            record["status"] = "refused"
            _save_workflows()
            raise HTTPException(422, str(exc)) from exc

    @app.post("/workflows/multilingual/resume")
    def api_resume_multilingual(req: WorkflowMultilingualResumeRequest, request: Request) -> dict[str, Any]:
        if not app.state.workflow_ok:
            raise HTTPException(503, "workflow_recovery_required")
        record = app.state.workflow_records.get(req.workflow_id)
        if (
            record is None
            or record.get("account_id") != req_account(request)
            or record.get("kind") != "multilingual"
        ):
            raise HTTPException(404, "workflow_not_found")
        if record.get("status") in {"completed", "fallback"}:
            return dict(record)
        record["halt_during_font_load"] = False
        try:
            return _run_multilingual(record)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/artifacts/export/cancel")
    def api_cancel_export(req: GenerateArtifactRequest, request: Request) -> dict[str, Any]:
        account = req_account(request)
        runtime.export_cancels.add((account, req.relative_path))
        return {"cancelled": True, "relative_path": req.relative_path, "complete": False}

    @app.post("/artifacts/export")
    def api_export_artifact(req: ExportArtifactRequest, request: Request) -> dict[str, Any]:
        fmt = req.format.strip().lower().lstrip(".")
        sandbox = runtime.tools.sandbox_for_account(req_account(request))
        if fmt in UNSUPPORTED_EXPORT_FORMATS:
            raise HTTPException(
                422,
                f"Unsupported export format '{fmt}'. No authorized provider configured; zero fake files generated.",
            )
        try:
            if fmt == "pdf":
                secs = req.sections or [{"heading": req.title, "body": req.content}]
                account = req_account(request)
                cancel_key = (account, req.relative_path)

                def cancelled() -> bool:
                    return cancel_key in runtime.export_cancels

                image_png = None
                if req.image_path:
                    image_file = sandbox.resolve_safe_path(req.image_path)
                    if not image_file.is_file():
                        raise ValueError("image_missing")
                    image_png = image_file.read_bytes()
                    if len(image_png) > 1_000_000:
                        raise ValueError("image_too_large")
                try:
                    return export_pdf(
                        sandbox,
                        relative_path=req.relative_path,
                        title=req.title,
                        sections=secs,
                        citations=req.citations,
                        intent=req.intent,
                        cancel_check=cancelled,
                        image_png=image_png,
                    )
                finally:
                    runtime.export_cancels.discard(cancel_key)
            if fmt == "xlsx":
                return export_xlsx(
                    sandbox,
                    relative_path=req.relative_path,
                    sheet_name=req.sheet_name,
                    headers=req.headers,
                    rows=req.rows,
                    include_references=req.include_references,
                    locale=req.locale,
                )
            if fmt in {"slides_html", "slides"}:
                return export_slides_html(
                    sandbox,
                    relative_path=req.relative_path,
                    title=req.title,
                    slides=req.slides,
                    audience=req.audience,
                    goal=req.goal,
                    outline_only=req.outline_only,
                    duration_minutes=req.duration_minutes,
                    replace_index=req.replace_index,
                    approved_slides=req.approved_slides,
                )
            if fmt in {"md", "txt", "json", "csv"}:
                return generate_artifact(
                    sandbox,
                    relative_path=req.relative_path,
                    title=req.title,
                    content=req.content,
                    fmt=fmt,
                )
            raise HTTPException(422, f"Unsupported export format '{fmt}'.")
        except SandboxViolationError as exc:
            raise HTTPException(403, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/artifacts/revise")
    def api_revise_artifact(req: ReviseArtifactRequest, request: Request) -> dict[str, Any]:
        try:
            return revise_document_copy(
                runtime.tools.sandbox_for_account(req_account(request)),
                source_rel=req.source_path,
                target_rel=req.target_path,
                revised_content=req.revised_content,
            )
        except SandboxViolationError as exc:
            raise HTTPException(403, str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/artifacts/share")
    def api_share_artifact(req: ShareArtifactRequest, request: Request) -> dict[str, Any]:
        try:
            return share_document_copy(
                runtime.tools.sandbox_for_account(req_account(request)),
                source_rel=req.source_path,
                target_rel=req.target_path,
                redact_personal=req.redact_personal,
            )
        except SandboxViolationError as exc:
            raise HTTPException(403, str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    def _artifact_bytes(request: Request, relative_path: str) -> tuple[str, bytes]:
        sandbox = runtime.tools.sandbox_for_account(req_account(request))
        try:
            target = sandbox.resolve_safe_path(relative_path)
        except SandboxViolationError as exc:
            raise HTTPException(403, str(exc)) from exc
        if not target.is_file():
            raise HTTPException(404, "artifact_not_found")
        return relative_path, target.read_bytes()

    @app.post("/artifacts/verify")
    def api_verify_artifact(req: GenerateArtifactRequest, request: Request) -> dict[str, Any]:
        sandbox = runtime.tools.sandbox_for_account(req_account(request))
        try:
            target = sandbox.resolve_safe_path(req.relative_path)
        except SandboxViolationError as exc:
            raise HTTPException(403, str(exc)) from exc
        if not target.is_file():
            return {
                "relative_path": req.relative_path,
                "verified": False,
                "status": "incomplete",
                "reason": "artifact_missing",
            }
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        return {
            "relative_path": req.relative_path,
            "verified": True,
            "status": "completed",
            "sha256": digest,
            "reason": None,
        }

    @app.get("/artifacts/preview")
    def api_preview_artifact(request: Request, path: str = Query(min_length=1, max_length=160)) -> dict[str, Any]:
        rel, data = _artifact_bytes(request, path)
        body: dict[str, Any] = {
            "path": rel,
            "sha256": hashlib.sha256(data).hexdigest(),
            "size_bytes": len(data),
            "revision_bytes": len(data),
        }
        if data.startswith(b"%PDF-"):
            parsed = extract_pdf_pages(data)
            body["page_count"] = len(parsed["pages"])
            body["text"] = "\n".join(page["text"] for page in parsed["pages"])
        else:
            body["text"] = data.decode("utf-8", errors="replace")
        return body

    @app.get("/artifacts/download")
    def api_download_artifact(request: Request, path: str = Query(min_length=1, max_length=160)) -> Response:
        _rel, data = _artifact_bytes(request, path)
        return Response(
            content=data,
            media_type="application/octet-stream",
            headers={"X-Vayu-SHA256": hashlib.sha256(data).hexdigest()},
        )

    def require_notes_write(account_id: str, device_id: str | None = None) -> None:
        if not runtime.memory.permission_granted("files.sandbox", account_id, device_id):
            raise HTTPException(403, "permission_required")

    @app.get("/notes")
    def api_list_notes(request: Request, q: str = Query("", max_length=120)) -> list[dict[str, Any]]:
        return runtime.notes_store.list_notes(account_id=req_account(request), query=q)

    @app.get("/notes/{note_id}")
    def api_get_note(note_id: str, request: Request) -> dict[str, Any]:
        try:
            return runtime.notes_store.get_note(note_id, account_id=req_account(request))
        except KeyError as exc:
            raise HTTPException(404, "note_not_found") from exc

    @app.post("/notes")
    def api_create_note(req: NoteCreateRequest, request: Request) -> dict[str, Any]:
        _require_running()
        require_notes_write(req_account(request), getattr(request.state, "device_id", None))
        _reject_if_storage_full(len(req.content.encode("utf-8")) + len(req.title.encode("utf-8")))
        try:
            assert_no_credentials(req.content)
            assert_no_credentials(req.title)
        except CredentialStorageForbiddenError:
            raise HTTPException(422, "sensitive_input") from None
        key = req.idempotency_key or request.headers.get("idempotency-key")
        if key and len(key) > 100:
            raise HTTPException(422, "invalid_key")
        try:
            return runtime.notes_store.create_note(
                account_id=req_account(request),
                title=req.title,
                content=req.content,
                tags=req.tags,
                idempotency_key=key,
            )
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        except OSError:
            raise HTTPException(503, "storage_commit_failed") from None

    @app.patch("/notes/{note_id}")
    def api_update_note(note_id: str, req: NotePatchRequest, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            runtime.notes_store.get_note(note_id, account_id=acct)
        except KeyError as exc:
            raise HTTPException(404, "note_not_found") from exc
        require_notes_write(acct, getattr(request.state, "device_id", None))
        if req.expected_revision is None:
            raise HTTPException(422, "expected_revision_required")
        try:
            if req.content is not None:
                assert_no_credentials(req.content)
            if req.title is not None:
                assert_no_credentials(req.title)
        except CredentialStorageForbiddenError:
            raise HTTPException(422, "sensitive_input") from None
        try:
            return runtime.notes_store.update_note(
                note_id,
                account_id=acct,
                title=req.title,
                content=req.content,
                tags=req.tags,
                expected_revision=req.expected_revision,
            )
        except KeyError as exc:
            raise HTTPException(404, "note_not_found") from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc
        except OSError:
            raise HTTPException(503, "storage_commit_failed") from None

    @app.delete("/notes/{note_id}")
    def api_delete_note(note_id: str, request: Request) -> dict[str, bool]:
        acct = req_account(request)
        try:
            runtime.notes_store.get_note(note_id, account_id=acct)
        except KeyError as exc:
            raise HTTPException(404, "note_not_found") from exc
        require_notes_write(acct, getattr(request.state, "device_id", None))
        try:
            runtime.notes_store.delete_note(note_id, account_id=acct)
            return {"deleted": True}
        except KeyError as exc:
            raise HTTPException(404, "note_not_found") from exc
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc

    @app.put("/drafts")
    def api_put_draft(req: DraftRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.drafts.put_draft(
                account_id=req_account(request),
                session_id=req.session_id,
                text=req.text,
            )
        except CredentialStorageForbiddenError:
            raise HTTPException(422, "sensitive_draft") from None

    @app.get("/drafts/preferences")
    def api_get_draft_preferences(request: Request) -> dict[str, Any]:
        return runtime.drafts.sensitive_preference(account_id=req_account(request))

    @app.put("/drafts/preferences")
    def api_put_draft_preferences(req: DraftPreferenceRequest, request: Request) -> dict[str, Any]:
        return runtime.drafts.set_sensitive_preference(
            account_id=req_account(request),
            store_sensitive=req.store_sensitive,
        )

    @app.get("/drafts/{session_id}")
    def api_get_draft(session_id: str, request: Request) -> dict[str, Any]:
        return runtime.drafts.get_draft(account_id=req_account(request), session_id=session_id)

    @app.get("/telemetry")
    def api_get_telemetry(request: Request) -> dict[str, Any]:
        return runtime.drafts.telemetry(account_id=req_account(request))

    @app.put("/telemetry")
    def api_put_telemetry(req: TelemetryRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.drafts.set_telemetry(
                account_id=req_account(request), enabled=req.enabled
            )
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.get("/conversations")
    def api_list_conversations(
        request: Request,
        include_archived: bool = Query(False),
        q: str = Query("", max_length=120),
        folder: str = Query("", max_length=48),
        updated_after: str = Query("", max_length=40),
    ) -> list[dict[str, Any]]:
        return runtime.notes_store.list_conversations(
            account_id=req_account(request),
            include_archived=include_archived,
            query=q,
            folder=folder,
            updated_after=updated_after,
        )

    @app.get("/history/search")
    def api_search_history(
        request: Request,
        q: str = Query("", max_length=120),
        folder: str = Query("", max_length=48),
        include_archived: bool = Query(False),
    ) -> dict[str, Any]:
        acct = req_account(request)
        conversations = runtime.notes_store.list_conversations(
            account_id=acct,
            include_archived=include_archived,
            query=q,
            folder=folder,
        )
        notes = runtime.notes_store.list_notes(account_id=acct, query=q)
        needle = q.strip().lower()
        tasks = [t for t in runtime.orchestrator.tasks.values() if t.account_id == acct]
        if needle:
            tasks = [
                t
                for t in tasks
                if needle in t.normalized_input.lower() or needle in t.summary.lower()
            ]
        empty = not conversations and not notes and not tasks
        return {
            "conversations": conversations,
            "notes": [
                {"note_id": n["note_id"], "title": n["title"], "revision": n["revision"]}
                for n in notes
            ],
            "tasks": [
                {"task_id": t.task_id, "status": t.status.value, "summary": t.summary[:180]}
                for t in reversed(tasks)
            ],
            "filters": {
                "q": q,
                "folder": folder,
                "include_archived": include_archived,
            },
            "alternative_filters": (
                ["clear q", "include archived conversations", "search notes"] if empty else []
            ),
        }

    @app.post("/conversations")
    def api_create_conversation(req: ConversationCreateRequest, request: Request) -> dict[str, Any]:
        return runtime.notes_store.create_conversation(
            account_id=req_account(request), title=req.title, folder=req.folder
        )

    @app.patch("/conversations/{conversation_id}")
    def api_update_conversation(
        conversation_id: str, req: ConversationPatchRequest, request: Request
    ) -> dict[str, Any]:
        try:
            return runtime.notes_store.update_conversation(
                conversation_id,
                account_id=req_account(request),
                title=req.title,
                folder=req.folder,
                pinned=req.pinned,
                archived=req.archived,
            )
        except KeyError as exc:
            raise HTTPException(404, "conversation_not_found") from exc
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc

    @app.delete("/conversations/{conversation_id}")
    def api_delete_conversation(
        conversation_id: str,
        request: Request,
        confirmed: bool = Query(False),
    ) -> dict[str, Any]:
        owned = runtime.notes_store.list_conversations(
            account_id=req_account(request), include_archived=True
        )
        if not any(item["conversation_id"] == conversation_id for item in owned):
            raise HTTPException(404, "conversation_not_found")
        if not confirmed:
            raise HTTPException(409, "confirmation_required")
        try:
            runtime.notes_store.delete_conversation(
                conversation_id, account_id=req_account(request)
            )
            return {
                "deleted": True,
                "retention": "The conversation was removed from the active index. Audit records stay append-only.",
            }
        except KeyError as exc:
            raise HTTPException(404, "conversation_not_found") from exc

    @app.post("/conversations/{conversation_id}/turns")
    def api_append_conversation_turn(
        conversation_id: str, req: ConversationTurnRequest, request: Request
    ) -> dict[str, Any]:
        try:
            assert_no_credentials(req.text)
        except CredentialStorageForbiddenError:
            raise HTTPException(422, "sensitive_input") from None
        try:
            return runtime.notes_store.append_conversation_turn(
                conversation_id,
                account_id=req_account(request),
                role=req.role,
                text=req.text,
            )
        except KeyError as exc:
            raise HTTPException(404, "conversation_not_found") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/conversations/{conversation_id}/export")
    def api_export_conversation(conversation_id: str, request: Request) -> dict[str, Any]:
        try:
            return runtime.notes_store.export_conversation(
                conversation_id, account_id=req_account(request)
            )
        except KeyError as exc:
            raise HTTPException(404, "conversation_not_found") from exc

    def schedule_view(item: dict[str, Any]) -> dict[str, Any]:
        view = dict(item)
        view["private"] = bool(view.get("private"))
        view["external_action"] = bool(view.get("external_action"))
        view["authorized_external"] = bool(view.get("authorized_external"))
        view["condition_met"] = bool(view.get("condition_met"))
        try:
            zone = ZoneInfo(str(view["timezone"]))
            nxt = datetime.fromisoformat(str(view["next_run_utc"]))
            if nxt.tzinfo is None:
                nxt = nxt.replace(tzinfo=UTC)
            view["next_run_local"] = nxt.astimezone(zone).isoformat()
            view["display_note"] = (
                f"Scheduled in {view['timezone']}. Local time {view['next_run_local']} "
                f"matches UTC {view['next_run_utc']}."
            )
        except (ValueError, ZoneInfoNotFoundError):
            view["next_run_local"] = view["next_run_utc"]
            view["display_note"] = "The stored timezone could not be displayed."
        return view

    @app.get("/schedule-execution")
    def api_schedule_execution() -> dict[str, Any]:
        return {
            "execution_mechanism": "explicit_tick",
            "background_scheduler": False,
            "reliable_while_host_sleeps": False,
            "render_free_tier_note": "A sleeping free tier is not a reliable background scheduler.",
        }

    @app.get("/schedule-caps")
    def api_get_schedule_caps(request: Request) -> dict[str, Any]:
        return runtime.sqlite.get_schedule_cap(account_id=req_account(request))

    @app.put("/schedule-caps")
    def api_put_schedule_caps(req: ScheduleCapRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request)
        account = req.account_id or "owner"
        try:
            return runtime.sqlite.set_schedule_cap(
                account_id=account, provider_call_cap=req.provider_call_cap
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/schedule-preferences")
    def api_get_schedule_preferences(request: Request) -> dict[str, Any]:
        return runtime.sqlite.get_schedule_preferences(account_id=req_account(request))

    @app.put("/schedule-preferences")
    def api_put_schedule_preferences(req: SchedulePreferenceRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.sqlite.set_schedule_preferences(
                account_id=req_account(request),
                quiet_start=req.quiet_start,
                quiet_end=req.quiet_end,
                timezone=req.timezone,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/schedules")
    def api_list_schedules(
        request: Request,
        view_timezone: str = Query("", max_length=64),
    ) -> list[dict[str, Any]]:
        rows = [schedule_view(item) for item in runtime.sqlite.list_schedules(account_id=req_account(request))]
        viewer = view_timezone.strip()
        if not viewer:
            return rows
        try:
            zone = ZoneInfo(viewer)
        except ZoneInfoNotFoundError as exc:
            raise HTTPException(422, "invalid_datetime_or_timezone") from exc
        viewed = []
        for row in rows:
            item = dict(row)
            nxt = datetime.fromisoformat(str(item["next_run_utc"]))
            if nxt.tzinfo is None:
                nxt = nxt.replace(tzinfo=UTC)
            item["view_timezone"] = viewer
            item["viewed_next_run"] = nxt.astimezone(zone).isoformat()
            item["display_note"] = (
                f"{item.get('display_note', '')} Viewed in {viewer} as {item['viewed_next_run']}. "
                "The stored instant is unchanged."
            ).strip()
            viewed.append(item)
        return viewed

    @app.post("/schedules")
    def api_create_schedule(req: ScheduleCreateRequest, request: Request) -> dict[str, Any]:
        _require_running()
        try:
            created = runtime.sqlite.create_schedule(
                account_id=req_account(request),
                title=req.title,
                timezone=req.timezone,
                interval_minutes=req.interval_minutes,
                start_at_utc=req.start_at_utc,
                end_at_utc=req.end_at_utc,
                private=req.private,
                external_action=req.external_action,
                authorized_external=req.authorized_external,
            )
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except sqlite3.OperationalError as exc:
            raise HTTPException(503, "storage_unavailable") from exc
        return schedule_view(created)

    @app.post("/schedules/{schedule_id}/condition")
    def api_schedule_condition(schedule_id: str, request: Request) -> dict[str, Any]:
        try:
            return schedule_view(
                runtime.sqlite.mark_schedule_condition(schedule_id, account_id=req_account(request))
            )
        except KeyError as exc:
            raise HTTPException(404, "schedule_not_found") from exc

    @app.patch("/schedules/{schedule_id}")
    def api_patch_schedule(schedule_id: str, req: SchedulePatchRequest, request: Request) -> dict[str, Any]:
        try:
            updated = runtime.sqlite.update_schedule(
                schedule_id,
                account_id=req_account(request),
                title=req.title,
                interval_minutes=req.interval_minutes,
                next_run_utc=req.next_run_utc,
                end_at_utc=req.end_at_utc,
                status=req.status,
            )
            return schedule_view(updated)
        except KeyError as exc:
            raise HTTPException(404, "schedule_not_found") from exc
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.delete("/schedules/{schedule_id}")
    def api_delete_schedule(schedule_id: str, request: Request) -> dict[str, bool]:
        try:
            runtime.sqlite.delete_schedule(schedule_id, account_id=req_account(request))
            return {"deleted": True}
        except KeyError as exc:
            raise HTTPException(404, "schedule_not_found") from exc
        except PermissionError as exc:
            raise HTTPException(403, "forbidden") from exc

    @app.post("/schedules/tick")
    def api_tick_schedules(req: ScheduleTickRequest, request: Request) -> dict[str, Any]:
        _require_running()
        fired = runtime.sqlite.tick_schedules(now_utc=req.now_utc, account_id=req_account(request))
        return {"fired": fired, "count": len(fired)}

    @app.get("/notifications")
    def api_list_notifications(request: Request) -> list[dict[str, Any]]:
        return runtime.sqlite.list_notifications(account_id=req_account(request))

    @app.post("/notifications/emit")
    def api_emit_notification(req: NotificationEmitRequest, request: Request) -> dict[str, Any]:
        return runtime.sqlite.emit_notification(
            account_id=req_account(request),
            dedup_key=req.dedup_key,
            severity=req.severity,
            message=req.message,
        )

    @app.post("/attachments/inspect")
    def api_inspect_attachment(req: AttachmentInspectRequest) -> dict[str, Any]:
        max_bytes = 5 * 1024 * 1024
        if req.size_bytes > max_bytes:
            raise HTTPException(413, "attachment_too_large")
        is_image = req.content_type.lower().startswith("image/")
        allowed_types = {
            "text/plain",
            "text/csv",
            "text/markdown",
            "application/json",
            "application/pdf",
        }
        if not is_image and req.content_type.lower() not in allowed_types:
            return {
                "supported": False,
                "reason": "unsupported_content_type",
                "message": "This attachment type is not parsed. Use text, CSV, Markdown, JSON, or PDF.",
                "filename": req.filename,
                "processing_destination": "none",
            }
        if req.require_vision or is_image:
            selection = runtime.providers.select_model_for_task(require_vision=True)
            if selection.get("error"):
                return {
                    "supported": False,
                    "reason": "no_vision_model_configured",
                    "message": "No vision-capable model is enabled and configured. Upload text/CSV/PDF or enable a vision model in Owner AI Vault.",
                    "filename": req.filename,
                    "modality": "image",
                    "entitlement": "not_checked",
                    "inference": "not_run",
                }
            return {
                "supported": False,
                "reason": "vision_entitlement_unverified",
                "message": (
                    "A vision-capable model is listed, but image entitlement and successful "
                    "inference have not been verified. No image was sent and no description was generated."
                ),
                "filename": req.filename,
                "modality": "image",
                "entitlement": "not_checked",
                "inference": "not_run",
            }
        return {
            "supported": True,
            "filename": req.filename,
            "content_type": req.content_type,
            "size_bytes": req.size_bytes,
            "processing_destination": "local_sandbox",
        }

    def _attachment_capabilities() -> dict[str, Any]:
        vision = runtime.providers.select_model_for_task(require_vision=True)
        languages = runtime.speech.languages()
        return {
            "document": {
                "status": "local_parser",
                "types": ["text/plain", "text/csv", "text/markdown", "application/json", "application/pdf"],
                "processing_destination": "local_parser",
            },
            "vision": {
                "status": "not_verified" if not vision.get("error") else "unavailable",
                "inference": "not_run",
                "selected_model": None,
            },
            "audio": {
                "status": "local_with_consent" if languages else "unavailable",
                "consent_required": True,
                "languages": languages,
                "processing_destination": "local_speech",
            },
        }

    def _attachment_view(item: dict[str, Any]) -> dict[str, Any]:
        if item.get("status") == "cancelled":
            return {
                "attachment_id": item["attachment_id"],
                "task_id": item["task_id"],
                "filename": item["filename"],
                "status": "cancelled",
                "extracted_text": "",
                "provider_sent": False,
                "processing_destination": item.get("processing_destination"),
            }
        return {key: value for key, value in item.items() if key != "account_id"}

    @app.post("/attachments")
    def api_store_attachment(req: AttachmentStoreRequest, request: Request) -> dict[str, Any]:
        if req.cancel:
            return {
                "status": "cancelled",
                "stored": False,
                "provider_sent": False,
                "processing_destination": "none",
            }
        try:
            filename = safe_filename(req.filename)
            raw = decode_attachment(req.content_base64)
            parsed = parse_attachment(
                filename=filename,
                content_type=req.content_type,
                raw=raw,
                consent=req.consent,
                speech_languages=runtime.speech.languages(),
                transcribe=runtime.speech.transcribe,
            )
        except AttachmentError as exc:
            raise HTTPException(exc.status_code, exc.code) from None
        attachment_id = f"att_{uuid.uuid4().hex[:12]}"
        item = {
            **parsed,
            "attachment_id": attachment_id,
            "account_id": req_account(request),
            "task_id": req.task_id,
            "status": "ready",
        }
        item["integrity_sha256"] = _attachment_digest(item)
        attachments[attachment_id] = item
        _save_attachments()
        return _attachment_view(item)

    @app.get("/attachments")
    def api_list_attachments(request: Request, task_id: str = Query(min_length=1, max_length=80)) -> dict[str, Any]:
        acct = req_account(request)
        items = [
            _attachment_view(item)
            for item in attachments.values()
            if item["account_id"] == acct and item["task_id"] == task_id and item.get("status") != "removed"
        ]
        return {"task_id": task_id, "attachments": items}

    @app.get("/attachments/{attachment_id}")
    def api_get_attachment(attachment_id: str, request: Request) -> dict[str, Any]:
        item = attachments.get(attachment_id)
        if item is None or item["account_id"] != req_account(request) or item.get("status") == "removed":
            raise HTTPException(404, "attachment_not_found")
        if item.get("integrity_sha256") != _attachment_digest(item):
            raise HTTPException(409, "attachment_integrity_failed")
        view = _attachment_view(item)
        view["integrity_verified"] = True
        return view

    @app.post("/attachments/{attachment_id}/summary")
    def api_summarize_attachment(attachment_id: str, request: Request) -> dict[str, Any]:
        item = attachments.get(attachment_id)
        if item is None or item["account_id"] != req_account(request) or item.get("status") == "removed":
            raise HTTPException(404, "attachment_not_found")
        if item.get("status") == "cancelled":
            raise HTTPException(409, "attachment_cancelled")
        if item.get("integrity_sha256") != _attachment_digest(item):
            raise HTTPException(409, "attachment_integrity_failed")
        return summarize_attachment(item)

    @app.post("/attachments/{attachment_id}/cancel")
    def api_cancel_attachment(attachment_id: str, request: Request) -> dict[str, Any]:
        item = attachments.get(attachment_id)
        if item is None or item["account_id"] != req_account(request) or item.get("status") == "removed":
            raise HTTPException(404, "attachment_not_found")
        item["status"] = "cancelled"
        item["extracted_text"] = ""
        item["preview"] = ""
        item["pages"] = []
        item["transcript"] = ""
        item["integrity_sha256"] = _attachment_digest(item)
        _save_attachments()
        return _attachment_view(item)

    @app.delete("/attachments/{attachment_id}")
    def api_delete_attachment(attachment_id: str, request: Request) -> dict[str, Any]:
        item = attachments.get(attachment_id)
        if item is None or item["account_id"] != req_account(request):
            raise HTTPException(404, "attachment_not_found")
        attachments.pop(attachment_id, None)
        _save_attachments()
        return {"attachment_id": attachment_id, "status": "removed", "provider_sent": False}

    @app.post("/intent/dry-run")
    def api_dry_intent(req: DryIntentRequest) -> dict[str, Any]:
        """Classify a fixture and a phrase. No tool is dispatched."""
        try:
            return classify(req.fixture, req.utterance)
        except DryIntentError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/intent/utterance")
    def api_utterance_plan(req: UtterancePlanRequest) -> dict[str, Any]:
        """Plan one contextual utterance. No tool is dispatched."""
        from vayu_engine.intent.utterance_plan import UtterancePlanError, plan_utterance

        try:
            return plan_utterance(req.context, req.utterance)
        except UtterancePlanError as exc:
            raise HTTPException(422, str(exc)) from exc

    dialogue_sessions: dict[str, Any] = {}

    @app.post("/intent/dialogue")
    def api_dialogue_plan(req: DialoguePlanRequest, request: Request) -> dict[str, Any]:
        """Advance one guided dialogue turn. No tool is dispatched."""
        from vayu_engine.intent.dialogue_plan import (
            DialoguePlanError,
            plan_dialogue_turn,
            start_dialogue,
        )

        key = f"{req_account(request)}\n{req.session_id}"
        try:
            if req.fixture:
                dialogue_sessions[key] = start_dialogue(req.fixture)
            state = dialogue_sessions.get(key)
            if state is None:
                raise DialoguePlanError("dialogue_not_started")
            return plan_dialogue_turn(state, req.utterance)
        except DialoguePlanError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/boundaries/calculate")
    def api_boundary_calculate(req: BoundaryRequest) -> dict[str, Any]:
        """Evaluate one documented boundary calculation from its arguments."""
        try:
            return {"group": req.group, "result": calculate(req.group, req.args)}
        except (BoundaryError, TypeError, ValueError) as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/answer/assist")
    def api_answer_assist(req: AnswerAssistRequest, request: Request) -> dict[str, Any]:
        if req.task == "math":
            try:
                converted = convert_units(req.prompt)
                if converted is not None:
                    return {"task": "math", "exact": True, **converted}
                res = safe_calculate(req.prompt)
                return {"task": "math", "exact": True, **res}
            except CalculatorError as exc:
                if str(exc) == "missing_conversion_inputs":
                    return {
                        "task": "math",
                        "exact": False,
                        "needs_input": True,
                        "missing": ["value", "from_unit", "to_unit"],
                        "question": "Which value and units should be converted? Nothing was invented.",
                    }
                raise HTTPException(422, str(exc)) from exc
        if req.task == "education":
            pref = runtime.memory.get_preference("detail", account_id=req_account(request))
            detail = (req.style or (pref.value if pref else "standard")).strip().lower()
            if detail == "concise":
                detail = "short"
            technical = any(token in req.prompt.lower() for token in ("code", "function", "api", "python", "javascript"))
            current = any(token in req.prompt.lower() for token in ("today", "current", "latest", "now"))
            code_match = re.search(r"`([^`]+)`", req.prompt)
            arithmetic = re.fullmatch(
                r"(?:what\s+is\s+)?(-?\d+(?:\.\d+)?)\s*(times|multiplied by|x|\*|\+|-|/)\s*(-?\d+(?:\.\d+)?)\??",
                req.prompt.strip(),
                flags=re.IGNORECASE,
            )
            if arithmetic:
                operator = {
                    "times": "*",
                    "multiplied by": "*",
                    "x": "*",
                    "*": "*",
                    "+": "+",
                    "-": "-",
                    "/": "/",
                }[arithmetic.group(2).lower()]
                expression = f"{arithmetic.group(1)} {operator} {arithmetic.group(3)}"
                calculated = safe_calculate(expression)
                answer_language = req.language if language_supported(req.language) else "en"
                wording = arithmetic_wording(
                    answer_language, req.prompt, expression, str(calculated["result"])
                )
                return {
                    "task": "education",
                    "style": "step_by_step",
                    "prompt": req.prompt,
                    "detail": detail if detail in {"short", "detailed", "beginner"} else "standard",
                    "language": answer_language,
                    "language_supported": language_supported(req.language),
                    "requested_language": req.language,
                    "explanation": wording["explanation"],
                    "result": calculated["result"],
                    "expression": expression,
                    "illustrative_only": False,
                    "measured_evidence": False,
                    "verified_documentation": False,
                    "evidence_class": "deterministic_arithmetic",
                    "source_required": False,
                    "preserved_syntax": None,
                    "example": {
                        "text": f"{expression} = {calculated['result']}",
                        "invented_real_data": False,
                    },
                    "worked_example": wording["worked_example"],
                    "check": wording["check"],
                    "note": wording["note"],
                }
            answer_language = req.language if language_supported(req.language) else "en"
            explanation = education_outline(answer_language, detail, req.prompt)
            support = outline_support(answer_language)
            return {
                "task": "education",
                "style": "step_by_step",
                "prompt": req.prompt,
                "detail": detail if detail in {"short", "detailed", "beginner"} else "standard",
                "language": answer_language,
                "language_supported": language_supported(req.language),
                "requested_language": req.language,
                "explanation": explanation,
                "illustrative_only": True,
                "measured_evidence": False,
                "verified_documentation": False,
                "evidence_class": "illustrative_guess" if technical else "learning_outline",
                "source_required": current,
                "preserved_syntax": code_match.group(1) if code_match else None,
                "example": {
                    "text": "Illustrative steps only. No measured result or real record is claimed.",
                    "invented_real_data": False,
                },
                "worked_example": support["worked_example"],
                "check": support["check"],
                "note": (
                    "This current question needs a retrieved source. No current fact was invented."
                    if current
                    else (
                        "The requested language is not supported by the local answer path."
                        if not language_supported(req.language)
                        else "Check worked numerical steps deterministically with task='math'."
                    )
                ),
            }
        if req.task == "quiz":
            if re.search(r"\barithmetic\b", req.prompt, flags=re.IGNORECASE):
                questions = [
                    {"id": 1, "question": "What is 6 times 7?", "answer_key": "42", "expression": "6 * 7"},
                    {"id": 2, "question": "What is 9 plus 8?", "answer_key": "17", "expression": "9 + 8"},
                    {"id": 3, "question": "What is 15 minus 4?", "answer_key": "11", "expression": "15 - 4"},
                ]
                for item in questions:
                    checked = safe_calculate(item["expression"])
                    if checked["result"] != item["answer_key"]:
                        raise HTTPException(500, "quiz_answer_mismatch")
                return {
                    "task": "quiz",
                    "topic": req.prompt,
                    "questions": questions,
                    "fabricated_citations": False,
                    "attribution": "Original arithmetic practice. No external source is claimed.",
                }
            return {
                "task": "quiz",
                "topic": req.prompt,
                "questions": [
                    {"id": 1, "question": f"Define the core purpose of {req.prompt}.", "answer_key": "Original summary tied to your supplied notes."},
                    {"id": 2, "question": f"Identify one limitation or assumption of {req.prompt}.", "answer_key": "Cite verified scope/constraints; avoid invented references."},
                ],
                "fabricated_citations": False,
            }
        if req.task == "plan_conflict":
            conflicts: list[str] = []
            seen_slots: dict[str, str] = {}
            for ev in req.events:
                slot = (ev.get("when") or "").strip()
                title = (ev.get("title") or "Event").strip()
                if slot and slot in seen_slots:
                    conflicts.append(f"Conflict at '{slot}' between '{seen_slots[slot]}' and '{title}'.")
                elif slot:
                    seen_slots[slot] = title
            return {
                "task": "plan_conflict",
                "conflicts": conflicts,
                "has_conflict": bool(conflicts),
                "writes_performed": 0,
            }
        if req.task == "troubleshoot":
            raw_error = req.error_text or req.prompt
            redacted_error = redact_text(raw_error)
            app.state.last_provider_error = redacted_error[:240]
            runtime.audit.record(
                session_id="provider",
                device=getattr(request.state, "device_id", "owner"),
                account_id=req_account(request),
                action_type="provider.error",
                summary="Provider error recorded with credential-like values removed",
                verdict=PolicyVerdict.ALLOW,
                risk_level=RiskLevel.LOW,
                rule_id="provider.error_redacted",
                outcome=AuditOutcome.FAILED,
                reason="provider_error_redacted",
                metadata={"error": redacted_error[:240]},
                persist_metadata=True,
            )
            err = raw_error.lower()
            if "permission" in err or "access denied" in err or "not granted" in err:
                cause = "permission_boundary"
                step = "Keep the denied permission off. Grant it only in Settings if that access is intended."
                blocker = "Missing permission blocks a real fix."
            elif "401" in err or "unauthorized" in err or "invalid api key" in err or "invalid credential" in err:
                cause = "invalid_credentials"
                step = "The provider rejected the credential. Check the masked vault status. Do NOT paste raw API keys into chat."
                blocker = ""
            elif "403" in err or "forbidden" in err or "entitlement" in err or "inaccessible" in err:
                cause = "entitlement_denied"
                step = "The credential was not accepted for this entitlement. This is not an invalid-key result. Do NOT paste raw API keys into chat."
                blocker = ""
            elif "quota" in err:
                cause = "quota_exhausted"
                step = "Shared quota is exhausted. Keep the saved task and wait for the documented reset. Do not rotate keys to bypass the quota."
                blocker = ""
            elif "429" in err or "rate limit" in err:
                cause = "rate_limited"
                step = "The provider asked for a wait. Retry only after the documented delay."
                blocker = ""
            elif "dependency" in err or "maven" in err:
                cause = "dependency_or_rate_limit"
                step = "Check exact registry status/cache and retry from an unrestricted host rather than wiping local config."
                blocker = ""
            elif "network" in err or "timeout" in err or "dns" in err:
                cause = "network_unreachable"
                step = "Retry the same request once and keep the original configuration."
                blocker = ""
            elif "build" in err or "compile" in err:
                cause = "build_failed"
                step = "Read the first compiler error and leave the existing files in place."
                blocker = ""
            else:
                cause = "needs_exact_log_context"
                step = "Inspect version, environment, and the smallest reproducible error line without deleting configuration."
                blocker = ""
            questions = []
            if not req.error_text:
                questions.append("What is the exact error text?")
            if not req.environment:
                questions.append("Which environment produced this error?")
            if not req.expected_behavior:
                questions.append("What behavior did you expect?")
            commands = []
            if (req.platform or "windows").lower() == "windows":
                commands = ["python -m pytest -q"]
            return {
                "task": "troubleshoot",
                "probable_cause": cause,
                "verified_root_cause": False,
                "cause_status": "probable",
                "next_step": step,
                "requests_raw_secret": False,
                "questions": questions,
                "inspected": {
                    "version": "0.4.0",
                    "environment": runtime.config.env,
                    "checkpoint_ok": app.state.checkpoint_ok,
                },
                "reversible_step": "Read the current version and the smallest error line.",
                "verified_before_change": False,
                "platform_commands": commands,
                "deletes_configuration": False,
                "blocker": blocker,
                "expected_results": {
                    "network": "network_unreachable",
                    "dependency": "dependency_or_rate_limit",
                    "build": "build_failed",
                    "permission": "permission_boundary",
                },
            }
        if req.third_party_material:
            raise HTTPException(422, "third_party_material_not_authorized")
        media_blocked = req.media_kind in {"image", "video"}
        draft = req.prompt
        if req.length == "short":
            draft = req.prompt[:80]
        return {
            "task": "creative",
            "prompt": req.prompt,
            "options": [
                {"id": "A", "summary": "Concise practical framing", "tradeoff": "Fast to read, less narrative color."},
                {"id": "B", "summary": "Structured storyboard framing", "tradeoff": "Clearer visual flow, longer draft."},
                {"id": "C", "summary": "Question-led exploration", "tradeoff": "Surfaces unknowns before a draft."},
            ],
            "voice": req.voice or "plain",
            "audience": req.audience or "general",
            "length": req.length or "medium",
            "format": req.format or "text",
            "fictional_concept": req.fictional_concept,
            "factual_claim": False,
            "media_kind": req.media_kind,
            "rendered_media_created": False,
            "media_tools_used": False,
            "media_status": "blocked" if media_blocked else "not_requested",
            "limitation": (
                "Video frame analysis is not implemented."
                if req.media_kind == "video"
                else "Image generation is not implemented."
                if req.media_kind == "image"
                else ""
            ),
            "next_step": (
                "Attach a still image or a text transcript instead of requesting video frames."
                if req.media_kind == "video"
                else "Use a text description. No image provider was called."
                if req.media_kind == "image"
                else ""
            ),
            "draft_preserved": True,
            "draft": draft,
            "download_available": False,
            "original_asset": True,
            "rubric": {
                "ideation_options": 3,
                "rewrite_ready": True,
                "short_message": req.length == "short" or len(draft) <= 80,
                "structured_long_form": req.length == "long",
            },
            "note": "Text concept only — no image/video provider invoked.",
        }

    @app.post("/state/backup/preview")
    def api_state_backup_preview(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        records = runtime.notes_store.export_records()
        tasks = [task for task in runtime.orchestrator.tasks.values()]
        return {
            "operation": "backup",
            "dispatched": False,
            "mutated": False,
            "claims_integrity_valid": False,
            "note_count": len(records["notes"]),
            "task_count": len(tasks),
            "sqlite_integrity_ok": runtime.sqlite.verify_integrity(),
            "schema_version": runtime.sqlite.migration_status()["schema_version"],
            "explanation": "Preview only. No backup blob was written.",
        }

    @app.post("/state/restore/preview")
    def api_state_restore_preview(req: StateRestoreRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        before = [row["title"] for row in runtime.sqlite.list_schedules(account_id="owner")]
        try:
            raw = runtime.sqlite._fernet.decrypt(req.backup_blob.encode("ascii"))
        except Exception as exc:
            raise HTTPException(422, "invalid_backup_token") from exc
        if req.sha256 and hashlib.sha256(raw).hexdigest() != req.sha256:
            raise HTTPException(422, "backup_sha256_mismatch")
        payload = json.loads(raw.decode("utf-8"))
        after = [row["title"] for row in runtime.sqlite.list_schedules(account_id="owner")]
        return {
            "operation": "restore",
            "dispatched": False,
            "mutated": before != after,
            "claims_integrity_valid": False,
            "schema_version": payload.get("schema_version"),
            "note_count": len(payload.get("notes") or []),
            "task_count": len(payload.get("tasks") or []),
            "explanation": "Preview only. The current database was not restored.",
        }

    @app.post("/state/migration/apply")
    def api_state_migration_apply(req: MigrationApplyRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        before = runtime.sqlite.migration_status()["applied_versions"]
        runtime.sqlite.cancel_migration = req.cancel
        try:
            runtime.sqlite._init_schema()
        except SQLiteIntegrityError as exc:
            runtime.sqlite.cancel_migration = False
            status = runtime.sqlite.migration_status()
            _record_incident(
                "migration_cancelled",
                containment="The schema migration stopped and the previous schema stayed in place.",
                rollback="Resume the migration only after the owner applies it again without cancel.",
                detail={
                    "reason": str(exc),
                    "applied_versions": status["applied_versions"],
                    "unchanged": status["applied_versions"] == before,
                },
            )
            return {
                "cancelled": True,
                "reason": str(exc),
                "schema_version": status["applied_versions"][-1],
                "applied_versions": status["applied_versions"],
                "unchanged": status["applied_versions"] == before,
                "integrity_ok": runtime.sqlite.verify_integrity(),
            }
        runtime.sqlite.cancel_migration = False
        status = runtime.sqlite.migration_status()
        return {
            "cancelled": False,
            "schema_version": status["schema_version"],
            "applied_versions": status["applied_versions"],
            "integrity_ok": runtime.sqlite.verify_integrity(),
        }

    @app.post("/state/backup")
    def api_state_backup(request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        if (
            not app.state.checkpoint_ok
            or not runtime.sqlite.verify_integrity()
            or getattr(app.state, "backup_hold", False)
        ):
            raise HTTPException(409, "backup_held_for_review")
        try:
            records = runtime.notes_store.export_records()
            tasks = [
                task.model_dump(mode="json")
                for task in runtime.orchestrator.tasks.values()
            ]
            return runtime.sqlite.export_encrypted_backup(
                notes=records["notes"],
                conversations=records["conversations"],
                tasks=tasks,
            )
        except SQLiteIntegrityError as exc:
            raise HTTPException(500, str(exc)) from exc

    @app.post("/state/restore")
    def api_state_restore(req: StateRestoreRequest, request: Request) -> dict[str, Any]:
        app.state.require_owner(request, require_fresh_reauth=True)
        try:
            restored = runtime.sqlite.restore_encrypted_backup(req.backup_blob, req.sha256)
            notes = restored.pop("notes", [])
            conversations = restored.pop("conversations", [])
            tasks = restored.pop("tasks", [])
            try:
                note_counts = runtime.notes_store.restore_records(notes, conversations)
            except ValueError as exc:
                raise SQLiteIntegrityError(str(exc)) from exc
            restored.update(note_counts)
            restored_tasks = 0
            for item in tasks:
                try:
                    task = TaskSession.model_validate(item)
                except Exception as exc:
                    raise SQLiteIntegrityError("invalid_backup_tasks") from exc
                if task.task_id not in runtime.orchestrator.tasks:
                    runtime.orchestrator.tasks[task.task_id] = task
                    restored_tasks += 1
            if restored_tasks:
                persist_state()
            restored["restored_tasks"] = restored_tasks
            return restored
        except SQLiteIntegrityError as exc:
            runtime.audit.record(
                session_id="state",
                device=getattr(request.state, "device_id", "owner"),
                account_id=req_account(request),
                action_type="state.restore",
                summary="Restore rejected",
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.HIGH,
                rule_id="state.restore.account",
                outcome=AuditOutcome.BLOCKED,
                reason=str(exc),
            )
            raise HTTPException(422, str(exc)) from exc

    @app.get("/diagnostics")
    def diagnostics(request: Request) -> dict[str, Any]:
        acct = req_account(request)
        acct_tasks = [t for t in runtime.orchestrator.tasks.values() if t.account_id == acct]
        return {
            "version": "0.4.0",
            "environment": runtime.config.env,
            "request_id": getattr(request.state, "request_id", ""),
            "checkpoint_ok": app.state.checkpoint_ok,
            "checkpoint_conflicts": [
                {"task_id": item["task_id"], "reason": item["reason"]}
                for item in app.state.checkpoint_conflicts
                if item.get("account_id") == acct
            ],
            "sqlite_integrity_ok": runtime.sqlite.verify_integrity(),
            "sqlite_recovered_from_damage": runtime.sqlite.recovered_from_damage,
            "sqlite_migrations": runtime.sqlite.migration_status(),
            "memory_enabled": runtime.memory.enabled_for(acct),
            "task_count": len(acct_tasks),
            "reminder_count": sum(1 for r in reminders.values() if r["account_id"] == acct),
            "calendar_event_count": sum(
                1
                for event in runtime.tools.calendar_events.values()
                if event.get("account_id", "owner") == acct
            ),
            "provider": runtime.providers.status_snapshot(),
            "model_events": runtime.providers.model_events(),
            "paired_device_count": sum(
                1 for d in app.state.devices.values() if d["account_id"] == acct and not d["revoked"]
            ),
            "secrets_exposed": False,
            "last_provider_error": getattr(app.state, "last_provider_error", ""),
        }

    @app.get("/providers/status")
    def providers_status() -> dict[str, Any]:
        return runtime.providers.status_snapshot()

    @app.post("/providers/route/preview")
    def providers_route_preview(req: TaskRouteRequest, request: Request) -> dict[str, Any]:
        previous = runtime.providers.last_route_blocker
        proposed = runtime.providers.route_task(
            text=req.text,
            require_vision=req.require_vision,
            require_tools=req.require_tools,
            critical=req.critical,
            feature=req.feature,
        )
        runtime.providers.last_route_blocker = previous
        return {
            "preview": True,
            "dispatched": False,
            "exercised": False,
            "paid_called": False,
            "request_id": getattr(request.state, "request_id", ""),
            "proposed": proposed,
            "explanation": (
                "Preview only. The route decision is not exercised and no model call was made."
            ),
        }

    @app.post("/providers/route")
    def providers_route(req: TaskRouteRequest, request: Request) -> dict[str, Any]:
        routed = runtime.providers.route_task(
            text=req.text,
            require_vision=req.require_vision,
            require_tools=req.require_tools,
            critical=req.critical,
            feature=req.feature,
        )
        routed["request_id"] = getattr(request.state, "request_id", "")
        return routed

    @app.post("/providers/stage")
    def providers_stage_begin(req: ProviderStageRequest, request: Request) -> dict[str, Any]:
        return runtime.providers.begin_response_stage(
            req.task_id, req.partial, account_id=req_account(request)
        )

    @app.post("/providers/stage/close")
    def providers_stage_close(req: ProviderStageCloseRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.providers.close_response_stage(req.task_id, account_id=req_account(request))
        except KeyError as exc:
            raise HTTPException(404, "stage_not_found") from exc

    @app.post("/providers/stage/recover")
    def providers_stage_recover(req: ProviderStageCloseRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.providers.recover_response_stage(
                req.task_id, account_id=req_account(request)
            )
        except KeyError as exc:
            raise HTTPException(404, "stage_not_found") from exc

    def _reason_key(account_id: str, task_id: str) -> str:
        return f"{account_id}:{task_id}"

    @app.post("/providers/reason")
    def providers_reason(req: ReasonStageRequest, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        key = _reason_key(account_id, req.task_id)
        existing = reason_stages.get(key)
        if existing and existing.get("status") in {"reasoned", "stopped", "reviewed"}:
            return {
                "task_id": req.task_id,
                "status": existing["status"],
                "reasoning_count": existing["reasoning_count"],
                "review_applied": existing.get("review_applied", False),
                "reused": True,
                "paid_called": False,
            }
        record = {
            "task_id": req.task_id,
            "account_id": account_id,
            "status": "reasoned",
            "reasoning_digest": hashlib.sha256(req.text.encode("utf-8")).hexdigest(),
            "dependencies": list(req.dependencies),
            "reasoning_count": 1,
            "review_applied": False,
            "paid_called": False,
        }
        reason_stages[key] = record
        _save_encrypted_items(reason_stage_path, list(reason_stages.values()))
        return {
            "task_id": req.task_id,
            "status": "reasoned",
            "reasoning_count": 1,
            "review_applied": False,
            "review_pending": True,
            "reused": False,
            "paid_called": False,
        }

    @app.post("/providers/reason/{task_id}/review")
    def providers_reason_review(task_id: str, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        record = reason_stages.get(_reason_key(account_id, task_id))
        if record is None:
            raise HTTPException(404, "reason_stage_not_found")
        if record.get("status") == "stopped":
            raise HTTPException(409, "reason_review_stopped")
        if record.get("review_applied"):
            return {
                "task_id": task_id,
                "status": "reviewed",
                "review_applied": True,
                "duplicate": True,
                "paid_called": False,
            }
        record["status"] = "reviewed"
        record["review_applied"] = True
        _save_encrypted_items(reason_stage_path, list(reason_stages.values()))
        return {
            "task_id": task_id,
            "status": "reviewed",
            "review_applied": True,
            "duplicate": False,
            "paid_called": False,
        }

    @app.post("/providers/reason/{task_id}/stop")
    def providers_reason_stop(task_id: str, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        record = reason_stages.get(_reason_key(account_id, task_id))
        if record is None:
            raise HTTPException(404, "reason_stage_not_found")
        if record.get("review_applied"):
            return {
                "task_id": task_id,
                "status": "reviewed",
                "reasoning_completed": True,
                "review_applied": True,
                "stopped": False,
            }
        record["status"] = "stopped"
        record["review_applied"] = False
        _save_encrypted_items(reason_stage_path, list(reason_stages.values()))
        return {
            "task_id": task_id,
            "status": "stopped",
            "reasoning_completed": True,
            "review_applied": False,
            "stopped": True,
            "paid_called": False,
        }

    @app.post("/providers/reason/{task_id}/resume")
    def providers_reason_resume(task_id: str, req: ReasonResumeRequest, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        record = reason_stages.get(_reason_key(account_id, task_id))
        if record is None:
            raise HTTPException(404, "reason_stage_not_found")
        if list(req.dependencies) != list(record.get("dependencies") or []):
            raise HTTPException(409, "reason_dependencies_changed")
        if record.get("status") == "stopped":
            record["status"] = "reviewed"
            record["review_applied"] = True
            _save_encrypted_items(reason_stage_path, list(reason_stages.values()))
            return {
                "task_id": task_id,
                "status": "reviewed",
                "reasoning_count": record["reasoning_count"],
                "review_applied": True,
                "reused": True,
                "resumed_review": True,
                "paid_called": False,
            }
        return {
            "task_id": task_id,
            "status": record["status"],
            "reasoning_count": record["reasoning_count"],
            "review_applied": record.get("review_applied", False),
            "reused": True,
            "paid_called": False,
        }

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
            "configuration": res.configuration,
            "authentication": res.authentication,
            "entitlement": res.entitlement,
            "inference": res.inference,
            "task_quality": res.task_quality,
            "discoverability": res.discoverability,
            "modality": res.modality,
        }

    @app.post("/providers/backoff")
    def providers_backoff(req: ProviderBackoffRequest) -> dict[str, Any]:
        if req.retry_after_ms is not None and req.delay_ms < req.retry_after_ms:
            raise HTTPException(422, "retry_before_server_interval")
        return app.state.backoff.schedule(req.delay_ms / 1000)

    @app.post("/providers/backoff/cancel")
    def providers_backoff_cancel() -> dict[str, Any]:
        return app.state.backoff.cancel()

    @app.get("/providers/backoff")
    def providers_backoff_status() -> dict[str, Any]:
        return app.state.backoff.snapshot()

    @app.post("/tasks/queue")
    def enqueue_bounded_task(req: QueueTaskRequest) -> dict[str, Any]:
        return app.state.task_queue.enqueue(req.label)

    @app.get("/tasks/queue")
    def bounded_task_queue() -> dict[str, Any]:
        return app.state.task_queue.status()

    @app.post("/providers/network-fault")
    def providers_network_fault(req: ProviderNetworkFaultRequest, request: Request) -> dict[str, Any]:
        account = req_account(request)
        existing = runtime.orchestrator.tasks.get(req.task_id)
        if existing is None or existing.account_id != account:
            raise HTTPException(404, "task_not_found")
        runtime.providers.begin_response_stage(
            req.task_id, req.partial, account_id=account
        )
        try:
            fault = runtime.providers.simulate_network_fault(
                fault=req.fault,
                expression=req.expression,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        closed = runtime.providers.close_response_stage(req.task_id, account_id=account)
        recovered = runtime.providers.recover_response_stage(req.task_id, account_id=account)
        again = runtime.providers.recover_response_stage(req.task_id, account_id=account)
        return {
            **fault,
            "task_id": req.task_id,
            "stage": closed.get("stage"),
            "recovered_partial": recovered.get("partial"),
            "recovery_applied": recovered.get("applied"),
            "duplicate_side_effect": again.get("duplicate_side_effect"),
        }

    @app.post("/providers/retry")
    def providers_retry(req: ProviderRetryRequest) -> dict[str, Any]:
        """One simulated cloud failure, then a local text fallback. No paid call."""
        try:
            return runtime.providers.retry_text_with_local_fallback(
                preferred_model=req.preferred_model,
                simulated_status=req.simulated_status,
                expression=req.expression,
                require_vision=req.require_vision,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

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

    async def recording_body(request: Request) -> bytes:
        return await request.body()

    @app.post("/voice/transcribe")
    def transcribe_recording(
        request: Request,
        raw: bytes = Depends(recording_body),
        language: str = Query(pattern="^[a-z]{2}$"),
    ) -> dict[str, Any]:
        """Recognise one recording on this machine. The text is a draft and runs nothing."""
        if not runtime.memory.permission_granted(
            "voice.microphone", req_account(request), getattr(request.state, "device_id", None)
        ):
            raise HTTPException(403, "permission_required")
        start = time.perf_counter()
        try:
            text = runtime.speech.transcribe(language, raw)
        except SpeechUnavailable:
            raise HTTPException(409, "speech_language_not_installed") from None
        except SpeechBusy:
            raise HTTPException(429, "speech_busy") from None
        except SpeechFailed:
            runtime.audit.record(
                session_id="speech",
                device=getattr(request.state, "device_id", "owner"),
                account_id=req_account(request),
                action_type="speech.recognition_failed",
                summary="Local speech recognition failed",
                verdict=PolicyVerdict.ALLOW,
                risk_level=RiskLevel.LOW,
                rule_id="speech.failure_redacted",
                outcome=AuditOutcome.FAILED,
                reason="speech_recognition_failed",
                metadata={"language": language, "audio_attached": False, "phrase_attached": False},
                persist_metadata=True,
            )
            raise HTTPException(502, "speech_recognition_failed") from None
        except ValueError:
            raise HTTPException(422, "invalid_audio_format") from None
        return {
            "text": text,
            "language": language,
            "stored": False,
            "provider": "local",
            "raw_audio_uploaded": False,
            "elapsed_ms": round((time.perf_counter() - start) * 1000),
        }

    @app.get("/voice/speech-scope")
    def get_speech_scope(request: Request) -> dict[str, Any]:
        return dict(_speech_scope(req_account(request)))

    @app.post("/voice/speech-scope")
    def set_speech_scope(req: SpeechScopeRequest, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        if req.selection == "cloud_speech" and (not req.consent or req.approved_scope != "cloud_speech"):
            raise HTTPException(403, "cloud_speech_consent_required")
        if req.selection == "local" and req.approved_scope != "local_transcription":
            raise HTTPException(403, "scope_not_approved")
        scope = {
            "provider": "local" if req.selection == "local" else "cloud_speech",
            "cloud_speech_authorized": req.selection == "cloud_speech",
            "consent": bool(req.consent) if req.selection == "cloud_speech" else False,
            "approved_scope": req.approved_scope,
            "cloud_speech_available": False,
            "uploaded": False,
        }
        app.state.speech_scopes[account_id] = scope
        runtime.audit.record(
            session_id="speech",
            device=getattr(request.state, "device_id", "owner"),
            account_id=account_id,
            action_type="speech.scope",
            summary="Speech scope recorded",
            verdict=PolicyVerdict.ALLOW,
            risk_level=RiskLevel.LOW,
            rule_id="speech.scope",
            outcome=AuditOutcome.EXECUTED,
            reason=req.approved_scope,
            metadata={
                "provider": scope["provider"],
                "consent": scope["consent"],
                "approved_scope": scope["approved_scope"],
                "uploaded": False,
            },
            persist_metadata=True,
        )
        return dict(scope)

    @app.post("/voice/cloud-transcribe")
    def cloud_transcribe(request: Request, raw: bytes = Depends(recording_body)) -> dict[str, Any]:
        del raw
        scope = _speech_scope(req_account(request))
        if not scope["cloud_speech_authorized"] or not scope["consent"]:
            raise HTTPException(403, "cloud_speech_consent_required")
        if scope["approved_scope"] != "cloud_speech":
            raise HTTPException(403, "scope_not_approved")
        return {
            "status": "cloud_speech_unavailable",
            "provider": "cloud_speech",
            "uploaded": False,
            "raw_audio_uploaded": False,
            "approved_scope": scope["approved_scope"],
        }

    @app.post("/voice/transcript-review")
    def review_transcript_submission(req: TranscriptReviewRequest, request: Request) -> dict[str, Any]:
        del request
        return {
            "destination": req.destination,
            "payload_type": "text",
            "raw_audio_included": False,
            "text": req.text,
            "provider_called": False,
            "submission_preview": {"kind": "text", "text": req.text},
        }

    @app.post("/plans")
    def create_plan(req: PlanCreateRequest, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        if req.action in {"book", "pay", "contact"}:
            raise HTTPException(403, "plan_action_not_authorized")
        dates = list(req.dates) or [task.date for task in req.tasks if task.date]
        if not dates:
            return {
                "status": "needs_input",
                "question": "Which dates should this plan use?",
                "schedule": None,
                "reminder_id": None,
            }
        task_rows = []
        for index, task in enumerate(req.tasks, start=1):
            task_rows.append(
                {
                    "task_id": f"pt_{index}",
                    "title": task.title,
                    "duration_minutes": task.duration_minutes,
                    "depends_on": task.depends_on,
                    "date": task.date,
                    "decision": task.decision,
                    "status": task.status,
                }
            )
        conflicts = []
        owned_events = [
            event
            for event in runtime.tools.calendar_events.values()
            if event.get("account_id", "owner") == acct
        ]
        for date in dates:
            for event in owned_events:
                if str(event.get("when", "")).startswith(date):
                    conflicts.append({"date": date, "event_id": event["event_id"], "title": event["title"]})
        unknown_durations = [
            task["title"] for task in task_rows if task["duration_minutes"] is None
        ]
        known_durations = [
            task["duration_minutes"]
            for task in task_rows
            if task["duration_minutes"] is not None
        ]
        total = None if unknown_durations else sum(known_durations)
        alternative = None
        if (
            req.constraint_minutes is not None
            and total is not None
            and total > req.constraint_minutes
        ):
            alternative = "Shorten the plan or move lower priority tasks past the constraint."
        reminder_id = None
        if req.authorize_reminder and not conflicts and dates:
            due = f"{dates[0]}T09:00" if "T" not in dates[0] else dates[0]
            due_utc = reminder_utc(due, req.timezone)
            reminder_id = f"rem_{uuid.uuid4().hex[:10]}"
            reminders[reminder_id] = {
                "reminder_id": reminder_id,
                "account_id": acct,
                "title": req.goal,
                "due_at_input": due,
                "due_at_utc": due_utc,
                "timezone": req.timezone,
                "private": True,
                "status": "scheduled",
                "idempotency_key": None,
                "created_at": datetime.now(UTC).isoformat(),
                "delivery": "durable_in_app",
            }
        plan_id = f"plan_{uuid.uuid4().hex[:10]}"
        item = {
            "plan_id": plan_id,
            "account_id": acct,
            "goal": req.goal,
            "deadline": req.deadline,
            "timezone": req.timezone,
            "dates": dates,
            "tasks": task_rows,
            "dependencies": [
                {"task_id": task["task_id"], "depends_on": task["depends_on"]} for task in task_rows
            ],
            "materials": req.materials,
            "unknowns": [f"{title} duration was not measured" for title in unknown_durations],
            "assumptions": (
                ["No measured duration was supplied. No minute total was invented."]
                if unknown_durations
                else ["Durations are estimates supplied with the plan."]
            ),
            "estimated_minutes": total,
            "duration_complete": not unknown_durations,
            "conflicts": conflicts,
            "review_required": bool(conflicts),
            "alternative": alternative,
            "decisions": [task["decision"] for task in task_rows if task["decision"]],
            "reminder_id": reminder_id,
            "booked": False,
            "paid": False,
            "contacted": False,
            "status": "draft",
        }
        plans[plan_id] = item
        persist_state()
        return item

    @app.get("/plans/{plan_id}")
    def get_plan(plan_id: str, request: Request) -> dict[str, Any]:
        item = plans.get(plan_id)
        if not item or item["account_id"] != req_account(request):
            raise HTTPException(404, "plan_not_found")
        return item

    @app.patch("/plans/{plan_id}")
    def update_plan(plan_id: str, req: PlanPatchRequest, request: Request) -> dict[str, Any]:
        item = plans.get(plan_id)
        if not item or item["account_id"] != req_account(request):
            raise HTTPException(404, "plan_not_found")
        item = dict(item)
        if req.tasks is not None:
            updated = []
            for index, task in enumerate(req.tasks, start=1):
                prior = item["tasks"][index - 1] if index - 1 < len(item["tasks"]) else {}
                updated.append(
                    {
                        "task_id": prior.get("task_id") or f"pt_{index}",
                        "title": task.title,
                        "duration_minutes": task.duration_minutes,
                        "depends_on": task.depends_on,
                        "date": task.date,
                        "decision": task.decision or prior.get("decision"),
                        "status": task.status,
                    }
                )
            item["tasks"] = updated
            item["decisions"] = [task["decision"] for task in updated if task.get("decision")]
        if req.decisions is not None:
            item["decisions"] = req.decisions
        plans[plan_id] = item
        persist_state()
        return item

    @app.get("/todos")
    def list_todos(request: Request) -> list[dict[str, Any]]:
        acct = req_account(request)
        return sorted(
            [item for item in todos.values() if item["account_id"] == acct],
            key=lambda item: item["created_at"],
        )

    @app.post("/todos")
    def create_todo(req: TodoCreateRequest, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            assert_no_credentials(req.title)
        except CredentialStorageForbiddenError:
            raise HTTPException(422, "sensitive_input") from None
        if req.idempotency_key:
            existing = next(
                (
                    item
                    for item in todos.values()
                    if item["account_id"] == acct and item.get("idempotency_key") == req.idempotency_key
                ),
                None,
            )
            if existing:
                if existing["title"] != req.title.strip():
                    raise HTTPException(409, "key_reused")
                return existing
        todo_id = f"todo_{uuid.uuid4().hex[:10]}"
        item = {
            "todo_id": todo_id,
            "account_id": acct,
            "title": req.title.strip(),
            "status": "open",
            "idempotency_key": req.idempotency_key,
            "created_at": datetime.now(UTC).isoformat(),
        }
        todos[todo_id] = item
        persist_state()
        return item

    @app.patch("/todos/{todo_id}")
    def update_todo(todo_id: str, req: TodoPatchRequest, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        item = todos.get(todo_id)
        if not item or item["account_id"] != acct:
            raise HTTPException(404, "todo_not_found")
        item = item.copy()
        if req.title is not None:
            try:
                assert_no_credentials(req.title)
            except CredentialStorageForbiddenError:
                raise HTTPException(422, "sensitive_input") from None
            item["title"] = req.title.strip()
        if req.status is not None:
            item["status"] = req.status
        todos[todo_id] = item
        persist_state()
        return item

    def reminder_view(item: dict[str, Any]) -> dict[str, Any]:
        view = dict(item)
        view.setdefault("delivery", "durable_in_app")
        view.setdefault("delivery_state", "pending")
        view["task_completed"] = view.get("status") == "completed"
        try:
            zone = ZoneInfo(str(view["timezone"]))
            due = datetime.fromisoformat(str(view["due_at_utc"]))
            if due.tzinfo is None:
                due = due.replace(tzinfo=UTC)
            view["due_at_local"] = due.astimezone(zone).isoformat()
        except (KeyError, ValueError, ZoneInfoNotFoundError):
            view["due_at_local"] = view.get("due_at_utc")
        return view

    @app.get("/reminders")
    def list_reminders(request: Request) -> list[dict[str, Any]]:
        acct = req_account(request)
        return sorted(
            [reminder_view(r) for r in reminders.values() if r["account_id"] == acct],
            key=lambda r: r["due_at_utc"],
        )

    @app.post("/reminders/tick")
    def tick_reminders(req: ReminderTickRequest, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        now_dt = datetime.fromisoformat(req.now_utc)
        if now_dt.tzinfo is None:
            now_dt = now_dt.replace(tzinfo=UTC)
        prefs = runtime.sqlite.get_schedule_preferences(account_id=acct)
        delivered: list[dict[str, Any]] = []
        for rid, item in list(reminders.items()):
            if item.get("account_id") != acct or item.get("status") != "scheduled":
                continue
            due = datetime.fromisoformat(str(item["due_at_utc"]))
            if due.tzinfo is None:
                due = due.replace(tzinfo=UTC)
            if now_dt < due or item.get("delivery_state") in {"due", "suppressed_quiet_hours"}:
                continue
            zone = ZoneInfo(str(prefs.get("timezone") or item.get("timezone") or "UTC"))
            quiet = _reminder_quiet(now_dt.astimezone(zone), prefs.get("quiet_start"), prefs.get("quiet_end"))
            updated = dict(item)
            updated["delivery_state"] = "suppressed_quiet_hours" if quiet else "due"
            updated["task_completed"] = False
            reminders[rid] = updated
            message = "Private reminder" if updated.get("private", True) or quiet else updated["title"]
            delivered.append(
                {
                    "reminder_id": rid,
                    "delivery_state": updated["delivery_state"],
                    "task_completed": False,
                    "notification_message": message,
                }
            )
        if delivered:
            persist_state()
        return {"delivered": delivered, "count": len(delivered)}

    @app.post("/reminders")
    def create_reminder(req: ReminderRequest, request: Request) -> dict[str, Any]:
        acct = req_account(request)
        try:
            assert_no_credentials(req.title)
        except CredentialStorageForbiddenError:
            raise HTTPException(422, "sensitive_input") from None
        due_utc = reminder_utc(req.due_at, req.timezone)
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
                if (existing["title"], existing["due_at_utc"], existing["timezone"], existing["private"]) != (
                    req.title.strip(), due_utc, req.timezone, req.private
                ):
                    raise HTTPException(409, "key_reused")
                return reminder_view(existing)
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
            "delivery_state": "pending",
            "task_completed": False,
        }
        reminders[rid] = item
        persist_state()
        return reminder_view(item)

    @app.patch("/reminders/{reminder_id}")
    def update_reminder(
        reminder_id: str, req: ReminderPatchRequest, request: Request
    ) -> dict[str, Any]:
        acct = req_account(request)
        item = reminders.get(reminder_id)
        if not item or item["account_id"] != acct:
            raise HTTPException(404, "reminder_not_found")
        item = item.copy()
        if req.title is not None:
            try:
                assert_no_credentials(req.title)
            except CredentialStorageForbiddenError:
                raise HTTPException(422, "sensitive_input") from None
            item["title"] = req.title.strip()
        if req.timezone is not None and req.due_at is None and req.timezone != item["timezone"]:
            raise HTTPException(422, "specify_due_time_for_new_timezone")
        if req.due_at is not None:
            tz_name = req.timezone or item["timezone"]
            item["due_at_utc"] = reminder_utc(req.due_at, tz_name)
            item["due_at_input"] = req.due_at
            item["timezone"] = tz_name
        if req.status is not None:
            item["status"] = req.status
        if req.private is not None:
            item["private"] = req.private
        reminders[reminder_id] = item
        persist_state()
        return reminder_view(item)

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
        if not app.state.checkpoint_ok:
            await ws.close(code=4503, reason="checkpoint_recovery_required")
            return
        if not compatible_client(ws.headers):
            await ws.close(code=4426, reason="upgrade_client")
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
                    if not app.state.checkpoint_ok or not app.state.valid(auth_header):
                        await ws.close(code=4401, reason="session_expired")
                        return
                    await ws.send_json(evt)
            while True:
                try:
                    evt = await asyncio.wait_for(q.get(), timeout=20.0)
                except TimeoutError:
                    evt = {"version": "1.0", "type": "ping", "seq": event_seq}
                if not app.state.checkpoint_ok or not app.state.valid(auth_header):
                    await ws.close(code=4401, reason="session_expired")
                    return
                await ws.send_json(evt)
        except WebSocketDisconnect:
            pass
        finally:
            if (q, acct) in ws_subscribers:
                ws_subscribers.remove((q, acct))

    @app.get("/security/status")
    def security_status(request: Request) -> dict[str, Any]:
        entries = runtime.audit.list_entries(limit=500, account_id=req_account(request))
        blocked_count = sum(1 for e in entries if e.outcome == AuditOutcome.BLOCKED)
        granted_perms = sum(
            1
            for p in runtime.memory.grants_for(req_account(request)).values()
            if p.granted
        )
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

    def _open_stream(stream_id: str, account_id: str) -> None:
        stream_logs[stream_id] = {
            "account_id": account_id,
            "finished": False,
            "events": [],
        }
        stream_order.append(stream_id)
        while len(stream_order) > 64:
            old = stream_order[0]
            record = stream_logs.get(old)
            if record is not None and not record.get("finished"):
                break
            stream_order.popleft()
            stream_logs.pop(old, None)

    def _remember_stream(stream_id: str, account_id: str, events: list[dict[str, Any]]) -> None:
        record = stream_logs.get(stream_id)
        if record is None:
            _open_stream(stream_id, account_id)
            record = stream_logs[stream_id]
        record["account_id"] = account_id
        record["finished"] = True
        record["events"] = list(events)

    @app.get("/commands/streams/{stream_id}")
    def resume_command_stream(
        stream_id: str,
        request: Request,
        after_seq: int = Query(default=0, ge=0),
    ):
        record = stream_logs.get(stream_id)
        if record is None or record["account_id"] != req_account(request):
            raise HTTPException(404, "stream_not_found")
        if not record["finished"]:
            raise HTTPException(409, "stream_in_progress")
        replay = []
        seen_seq: set[int] = set()
        for item in record["events"]:
            seq = int(item["seq"])
            if seq <= after_seq or seq in seen_seq:
                continue
            seen_seq.add(seq)
            replay.append(item)

        def events():
            for item in replay:
                yield json.dumps(item) + "\n"

        return StreamingResponse(
            events(), media_type="application/x-ndjson", headers={"X-Accel-Buffering": "no"}
        )

    @app.post("/commands/stream")
    async def stream(req: CommandRequest, request: Request):
        loop = asyncio.get_running_loop()
        queue = asyncio.Queue()
        cancel = threading.Event()
        stream_id = uuid.uuid4().hex
        account_id = req_account(request)
        stamped: list[dict[str, Any]] = []
        seq = 0

        def stamp(item: dict[str, Any]) -> dict[str, Any]:
            nonlocal seq
            seq += 1
            event = dict(item)
            event["seq"] = seq
            event["stream_id"] = stream_id
            terminal = event.get("state") in {
                "completed",
                "failed",
                "cancelled",
                "interrupted",
                "unknown",
                "blocked",
            } or "task" in event or "error" in event
            event["streaming"] = not terminal
            event["complete"] = bool(
                event.get("state") == "completed"
                or (isinstance(event.get("task"), dict) and event["task"].get("status") == "completed")
            )
            stamped.append(event)
            record = stream_logs.get(stream_id)
            if record is not None and record.get("account_id") == account_id:
                record["events"] = list(stamped)
            return event

        def progress(message):
            loop.call_soon_threadsafe(queue.put_nowait, {"phase": message})
            return not cancel.is_set()

        async def produce():
            async with app.state.lock:
                start = time.perf_counter()
                try:
                    if not app.state.checkpoint_ok:
                        raise HTTPException(503, "checkpoint_recovery_required")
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
                            "state": task.status.value,
                        }
                    )
                except HTTPException as exc:
                    queue.put_nowait({"error": exc.detail, "state": "failed"})
                except (OSError, ValueError, RuntimeError):
                    queue.put_nowait(
                        {
                            "error": "Check history before retrying.",
                            "retry": "check_history_then_retry",
                            "executed": "unknown",
                            "state": "unknown",
                        }
                    )
                finally:
                    queue.put_nowait(None)

        _open_stream(stream_id, account_id)

        async def events():
            worker = asyncio.create_task(produce())
            try:
                while (item := await queue.get()) is not None:
                    yield json.dumps(stamp(item)) + "\n"
            finally:
                cancel.set()
                while not worker.done():
                    try:
                        await asyncio.shield(worker)
                    except asyncio.CancelledError:
                        continue
                while not queue.empty():
                    item = queue.get_nowait()
                    if item is not None:
                        stamp(item)
                if not any("task" in item or "error" in item or "state" in item for item in stamped):
                    stamp(
                        {
                            "state": "interrupted",
                            "retry": "check_history_then_retry",
                        }
                    )
                _remember_stream(stream_id, account_id, stamped)

        return StreamingResponse(
            events(), media_type="application/x-ndjson", headers={"X-Accel-Buffering": "no"}
        )

    @app.post("/commands", response_model=TaskSession)
    def submit_command(req: CommandRequest, request: Request) -> TaskSession:
        return run(req, request)

    def _bind_command_attachments(req: CommandRequest, account_id: str) -> list[dict[str, Any]]:
        ids = list(req.attachment_ids or [])
        if not ids:
            return []
        if len(ids) > 8 or len(set(ids)) != len(ids):
            raise HTTPException(422, "invalid_attachment_ids")
        bound: list[dict[str, Any]] = []
        for attachment_id in ids:
            if not re.fullmatch(r"att_[a-f0-9]{12}", attachment_id):
                raise HTTPException(422, "invalid_attachment_ids")
            item = attachments.get(attachment_id)
            if item is None or item["account_id"] != account_id or item.get("status") == "removed":
                raise HTTPException(404, "attachment_not_found")
            if item.get("status") == "cancelled":
                raise HTTPException(409, "attachment_cancelled")
            if item.get("integrity_sha256") != _attachment_digest(item):
                raise HTTPException(409, "attachment_integrity_failed")
            bound.append(item)
        return bound

    def _apply_bound_attachments(task: TaskSession, bound: list[dict[str, Any]], text: str) -> None:
        summaries = [summarize_attachment(item) for item in bound]
        task.context_snapshot["attachment_ids"] = [item["attachment_id"] for item in bound]
        task.context_snapshot["attachment_filenames"] = [item["filename"] for item in bound]
        task.context_snapshot["attachment_provider_sent"] = False
        task.context_snapshot["attachment_untrusted"] = True
        task.context_snapshot["attachment_instructions_executed"] = False
        lowered = text.lower()
        asks = task.mode == AgentMode.ASK or any(
            token in lowered for token in ("summarize", "summary", "attachment", "attached", "read ")
        ) or any(item["filename"].lower() in lowered for item in bound)
        if not asks:
            return
        parts = []
        for item, summary in zip(bound, summaries, strict=True):
            if item.get("modality") == "image" and not str(item.get("extracted_text") or "").strip():
                parts.append(
                    f"{item['filename']}: No visual description was generated. Visual inference was not run."
                )
            else:
                parts.append(f"{item['filename']}: {summary['summary']}")
        task.summary = "\n".join(parts)
        task.context_snapshot["attachment_summaries"] = [
            {
                "attachment_id": summary["attachment_id"],
                "filename": summary["filename"],
                "provider_sent": False,
                "fabricated_page_summary": False,
            }
            for summary in summaries
        ]

    def run(req: CommandRequest, request: Request, progress=None):
        _require_running()
        acct = req_account(request)
        if bool(req.text) == bool(req.voice_transcript_hint):
            raise HTTPException(422, "one_command_required")
        text = req.text or req.voice_transcript_hint
        try:
            assert_no_credentials(text)
        except CredentialStorageForbiddenError:
            if not VAULT_CHAT_PATTERN.search(text):
                raise HTTPException(422, "sensitive_input") from None
        bound_attachments = _bind_command_attachments(req, acct)
        held, remaining, held_model = runtime.providers.quota_hold()
        if held and req.mode == "agent":
            from vayu_engine.agent.orchestrator import AgentMode, TaskSession, TaskStatus

            task = TaskSession(
                session_id=req.session_id,
                account_id=acct,
                mode=AgentMode.AGENT,
                origin_device=req.device,
                active_device=req.device,
                raw_input=text,
                normalized_input=text,
                status=TaskStatus.BLOCKED,
                summary=(
                    f"Shared quota is exhausted for {held_model}. "
                    f"The command was saved and not executed. Retry after {remaining}s."
                ),
                context_snapshot={
                    "quota_checkpoint": True,
                    "held_model": held_model,
                    "retry_after_seconds": remaining,
                    "dispatch_count": 0,
                },
            )
            runtime.orchestrator.tasks[task.task_id] = task
            persist_state()
            return task
        key = request.headers.get("idempotency-key")
        agent = runtime.orchestrator
        if key and len(key) > 100:
            raise HTTPException(422, "invalid_key")
        scoped_key = f"{acct}:{key}" if key else None
        if scoped_key and scoped_key in seen:
            task = agent.tasks.get(seen[scoped_key] or "")
            same = task and (acct, req.mode, req.session_id, req.device) == (
                task.account_id,
                task.mode,
                task.session_id,
                task.origin_device,
            )
            same_attachments = bool(task) and (task.context_snapshot.get("attachment_ids") or []) == [
                item["attachment_id"] for item in bound_attachments
            ]
            if not (
                task
                and same_attachments
                and ((same and text == task.raw_input) or (acct == task.account_id and text in task.follow_ups))
            ):
                raise HTTPException(409, "key_reused")
            return task
        with app.state.task_admit_lock:
            owned = sum(1 for item in agent.tasks.values() if item.account_id == acct)
            if owned >= runtime.config.max_tasks_per_account:
                raise HTTPException(409, "task_capacity")
            if len(agent.tasks) >= 200:
                raise HTTPException(409, "clear_history")
            persist_state()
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
                device_id=getattr(request.state, "device_id", None),
            )
        if scoped_key:
            seen[scoped_key] = task.task_id
        request_id = getattr(request.state, "request_id", "")
        task.context_snapshot = dict(task.context_snapshot)
        task.context_snapshot["request_id"] = request_id
        if bound_attachments:
            _apply_bound_attachments(task, bound_attachments, text or "")
        runtime.audit.record(
            session_id=task.session_id,
            device=task.active_device,
            account_id=acct,
            action_type="command.lifecycle",
            summary="Command lifecycle recorded",
            verdict=PolicyVerdict.ALLOW,
            risk_level=RiskLevel.LOW,
            rule_id="command.lifecycle",
            outcome=AuditOutcome.EXECUTED,
            reason=task.status.value,
            metadata={"request_id": request_id, "task_id": task.task_id, "status": task.status.value},
            persist_metadata=True,
        )
        persist_state()
        emit_event(
            "task.updated",
            task.task_id,
            acct,
            {"status": task.status.value, "mode": task.mode.value, "plan_version": task.plan_version},
        )
        _record_command_outcome(task, acct)
        return task

    def _record_command_outcome(task: TaskSession, account_id: str) -> None:
        status = task.status.value
        if status in {"completed", "failed", "cancelled"}:
            runtime.sqlite.emit_notification(
                account_id=account_id,
                dedup_key=f"task:{task.task_id}:{status}"[:80],
                severity="info" if status == "completed" else "warn",
                message=f"Task {task.task_id} finished with status {status}",
            )
        conversation_id = task.session_id
        if not conversation_id.startswith("conv_"):
            return
        try:
            runtime.notes_store.append_conversation_turn(
                conversation_id,
                account_id=account_id,
                role="user",
                text=(task.raw_input or task.normalized_input or "")[:1500],
            )
            runtime.notes_store.append_conversation_turn(
                conversation_id,
                account_id=account_id,
                role="assistant",
                text=(task.summary or status)[:1500],
            )
        except (KeyError, ValueError):
            return

    @app.post("/tasks/{task_id}/confirm", response_model=TaskSession)
    def confirm_task(task_id: str, req: ConfirmTaskRequest, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing is None or existing.account_id != acct:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
        persist_state()
        try:
            task = runtime.orchestrator.resolve_confirmation(
                task_id=task_id,
                approved=req.approved,
                device=req.device,
                approval_id=req.approval_id,
                plan_version=req.plan_version,
                approval_digest=req.approval_digest,
                device_id=getattr(request.state, "device_id", None),
            )
            persist_state()
            emit_event("task.updated", task.task_id, acct, {"status": task.status.value})
            _record_command_outcome(task, acct)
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
        if existing is None or existing.account_id != acct:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
        try:
            task = runtime.orchestrator.edit_plan(
                task_id=task_id,
                step_index=req.step_index,
                recipient=req.recipient,
                summary=req.summary,
                parameters=req.parameters,
                device=req.device,
                device_id=request.state.device_id,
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
        if existing is None or existing.account_id != acct:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
        try:
            task = runtime.orchestrator.execute_plan(
                task_id=task_id,
                device=req.device,
                device_id=request.state.device_id,
                handoff=req.handoff,
            )
            persist_state()
            emit_event("task.updated", task.task_id, acct, {"status": task.status.value})
            _record_command_outcome(task, acct)
            return task
        except AcknowledgementWithheld:
            # The local effect is saved. Do not deliver the task receipt on this connection.
            persist_state()
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                time.sleep(0.05)
            return Response(status_code=204)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/tasks/{task_id}/cancel", response_model=TaskSession)
    def cancel_task_route(task_id: str, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing is None or existing.account_id != acct:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
        try:
            task = runtime.orchestrator.cancel_task(task_id=task_id)
            persist_state()
            emit_event("task.updated", task.task_id, acct, {"status": task.status.value})
            _record_command_outcome(task, acct)
            return task
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/tasks/{task_id}/undo", response_model=TaskSession)
    def undo_task_route(task_id: str, req: ExecutePlanRequest, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing is None or existing.account_id != acct:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
        try:
            task = runtime.orchestrator.undo_layout(
                task_id=task_id, device=req.device, device_id=request.state.device_id
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        publish(task)
        return task

    @app.post("/tasks/{task_id}/pause", response_model=TaskSession)
    def pause_task_route(task_id: str, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing is None or existing.account_id != acct:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
        try:
            task = runtime.orchestrator.pause_task(task_id=task_id)
            persist_state()
            return task
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/tasks/{task_id}/resume", response_model=TaskSession)
    def resume_task_route(task_id: str, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing is None or existing.account_id != acct:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
        try:
            task = runtime.orchestrator.resume_task(task_id=task_id)
            persist_state()
            emit_event("task.updated", task.task_id, acct, {"status": task.status.value})
            return task
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/tasks/{task_id}/verify", response_model=TaskSession)
    def verify_task_route(task_id: str, request: Request) -> TaskSession:
        acct = req_account(request)
        existing = runtime.orchestrator.tasks.get(task_id)
        if existing is None or existing.account_id != acct:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
        try:
            task = runtime.orchestrator.verify_task(task_id=task_id)
            persist_state()
            return task
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.get("/tasks", response_model=list[TaskSession])
    def list_tasks(
        request: Request,
        q: str = Query("", max_length=120),
        offset: int = Query(0, ge=0),
        limit: int = Query(0, ge=0, le=200),
    ) -> list[TaskSession]:
        acct = req_account(request)
        expire_desktop_jobs()
        items = [t for t in runtime.orchestrator.tasks.values() if t.account_id == acct]
        if q.strip():
            needle = q.strip().lower()
            items = [
                t
                for t in items
                if needle in t.normalized_input.lower() or needle in t.summary.lower()
            ]
        ordered = list(reversed(items))
        if limit:
            return ordered[offset : offset + limit]
        return ordered[offset:]

    @app.get("/tasks/{task_id}", response_model=TaskSession)
    def get_task(task_id: str, request: Request) -> TaskSession:
        acct = req_account(request)
        expire_desktop_jobs()
        task = runtime.orchestrator.tasks.get(task_id)
        if task is None or task.account_id != acct:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.get("/audit", response_model=list[AuditEntry])
    def list_audit(request: Request, limit: int = Query(100, ge=1, le=200)) -> list[AuditEntry]:
        return runtime.audit.list_entries(limit=limit, account_id=req_account(request))

    @app.post("/audit/{entry_id}/reverse", response_model=AuditEntry)
    def reverse_audit_entry(entry_id: str, request: Request) -> AuditEntry:
        try:
            target = next(
                (
                    e
                    for e in runtime.audit.list_entries(1000, account_id=req_account(request))
                    if e.entry_id == entry_id
                ),
                None,
            )
            if target is None:
                raise HTTPException(status_code=404, detail="audit_entry_not_found")
            if target:
                scope = {
                    "create_note": "files.sandbox",
                    "delete_file": "files.sandbox",
                    "organize_files": "files.sandbox",
                    "create_event": "calendar.events",
                    "delete_event": "calendar.events",
                }.get(target.action_type)
                if not scope or not runtime.memory.permission_granted(
                    scope, req_account(request), getattr(request.state, "device_id", None)
                ):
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
    def get_memory(request: Request) -> dict[str, Any]:
        return runtime.memory.export_all(req_account(request))

    @app.get("/memory/export")
    def export_memory(request: Request) -> dict[str, Any]:
        return runtime.memory.export_all(req_account(request))

    @app.patch("/memory/settings")
    def update_memory_settings(req: MemorySettingsRequest, request: Request) -> dict[str, bool]:
        enabled = runtime.memory.set_memory_enabled(req.enabled, account_id=req_account(request))
        return {"memory_enabled": enabled}

    @app.post("/memory/preview")
    def preview_memory(req: MemoryPreviewRequest, request: Request) -> dict[str, Any]:
        if req.action not in {"review", "correct", "delete"}:
            raise HTTPException(422, "unsupported_memory_action")
        account_id = req_account(request)
        exported = runtime.memory.export_all(account_id)
        current = next((item for item in exported["preferences"] if item["key"] == req.key), None)
        body: dict[str, Any] = {
            "preview": True,
            "mutated": False,
            "account_id": account_id,
            "action": req.action,
            "key": req.key,
            "current_value": None if current is None else current.get("value"),
            "proposed_value": req.value if req.action == "correct" else None,
            "memory_enabled": exported.get("memory_enabled"),
            "claims_completed": False,
            "preview_id": None,
            "ask_again": False,
            "explanation": (
                "Preview only. The selected memory entry was not corrected or deleted."
            ),
        }
        if req.action == "delete" and current is not None:
            _value, _updated, fingerprint = _memory_fingerprint(account_id, req.key)
            preview_id = f"mdl_{uuid.uuid4().hex[:10]}"
            with memory_delete_lock:
                memory_deletes[preview_id] = {
                    "preview_id": preview_id,
                    "account_id": account_id,
                    "key": req.key,
                    "fingerprint": fingerprint,
                    "current_value": body["current_value"],
                    "status": "previewed",
                    "completed_atomically": None,
                    "cancel_requested": False,
                }
                _save_memory_deletes()
            body["preview_id"] = preview_id
            body["fingerprint"] = fingerprint
        return body

    def _owned_memory_delete(preview_id: str, account_id: str) -> dict[str, Any]:
        record = memory_deletes.get(preview_id)
        if record is None or record.get("account_id") != account_id:
            raise HTTPException(404, "memory_delete_not_found")
        return record

    @app.post("/memory/delete/execute")
    def execute_memory_delete(req: MemoryDeleteExecuteRequest, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        with memory_delete_lock:
            record = _owned_memory_delete(req.preview_id, account_id)
            if record["status"] == "completed":
                raise HTTPException(409, "memory_delete_already_completed")
            if record["status"] == "cancelled":
                raise HTTPException(409, "memory_delete_cancelled")
            value, _updated, fingerprint = _memory_fingerprint(account_id, str(record["key"]))
            if fingerprint != record.get("fingerprint"):
                record["status"] = "stale"
                record["completed_atomically"] = False
                _save_memory_deletes()
                raise HTTPException(
                    409,
                    {
                        "error": "consequence_changed",
                        "ask_again": True,
                        "current_value": value,
                        "deleted": False,
                    },
                )
            record["status"] = "prepared"
            record["cancel_requested"] = False
            _save_memory_deletes()
        if os.environ.get("VAYU_PAUSE_AFTER_MEMORY_PREPARE") == "1":
            marker = runtime.config.data_dir / "memory_delete.pause"
            marker.write_text("paused", encoding="utf-8")
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                with memory_delete_lock:
                    current = memory_deletes.get(req.preview_id) or {}
                    if current.get("cancel_requested") or current.get("status") == "cancelled":
                        break
                time.sleep(0.05)
            marker.unlink(missing_ok=True)
        with memory_delete_lock:
            record = _owned_memory_delete(req.preview_id, account_id)
            if record.get("cancel_requested") or record.get("status") == "cancelled":
                record["status"] = "cancelled"
                record["completed_atomically"] = False
                _save_memory_deletes()
                return {
                    "preview_id": req.preview_id,
                    "status": "cancelled",
                    "deleted": False,
                    "completed_atomically": False,
                    "key": record["key"],
                }
            value, _updated, fingerprint = _memory_fingerprint(account_id, str(record["key"]))
            if fingerprint != record.get("fingerprint"):
                record["status"] = "stale"
                record["completed_atomically"] = False
                _save_memory_deletes()
                raise HTTPException(
                    409,
                    {
                        "error": "consequence_changed",
                        "ask_again": True,
                        "current_value": value,
                        "deleted": False,
                    },
                )
            deleted = runtime.memory.delete_preference(str(record["key"]), account_id=account_id)
            record["status"] = "completed" if deleted else "missing"
            record["completed_atomically"] = bool(deleted)
            _save_memory_deletes()
            return {
                "preview_id": req.preview_id,
                "status": record["status"],
                "deleted": bool(deleted),
                "completed_atomically": bool(deleted),
                "key": record["key"],
            }

    @app.post("/memory/delete/{preview_id}/cancel")
    def cancel_memory_delete(preview_id: str, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        with memory_delete_lock:
            record = _owned_memory_delete(preview_id, account_id)
            if record["status"] == "completed":
                return {
                    "preview_id": preview_id,
                    "status": "completed",
                    "deleted": True,
                    "completed_atomically": True,
                    "cancelled": False,
                }
            record["cancel_requested"] = True
            if record["status"] in {"previewed", "prepared", "stale"}:
                record["status"] = "cancelled"
                record["completed_atomically"] = False
            _save_memory_deletes()
            return {
                "preview_id": preview_id,
                "status": record["status"],
                "deleted": False,
                "completed_atomically": False,
                "cancelled": True,
            }

    @app.post("/memory/delete/{preview_id}/resume")
    def resume_memory_delete(preview_id: str, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        with memory_delete_lock:
            record = _owned_memory_delete(preview_id, account_id)
            present = runtime.memory.get_preference(str(record["key"]), account_id=account_id) is not None
            if record["status"] == "completed" and not present:
                completed = True
            elif present:
                completed = False
            else:
                completed = record["status"] == "completed"
            return {
                "preview_id": preview_id,
                "status": record["status"],
                "key": record["key"],
                "present": present,
                "completed_atomically": completed,
                "deleted": not present and record["status"] == "completed",
                "assumed": False,
            }

    @app.post("/memory/preferences")
    def set_preference(req: PreferenceRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.memory.set_preference(
                req.key,
                req.value,
                is_sensitive=req.is_sensitive,
                account_id=req_account(request),
                purpose=req.purpose,
            ).model_dump()
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            status = 422 if str(exc) == "preference_purpose_required" else 403
            raise HTTPException(status_code=status, detail=str(exc)) from exc

    @app.post("/memory/contacts")
    def upsert_contact(req: ContactRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.memory.upsert_contact(
                name=req.name,
                preferred_channel=req.preferred_channel,
                handle=req.handle,
                relationship_notes=req.relationship_notes,
                account_id=req_account(request),
            ).model_dump()
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.post("/memory/projects")
    def upsert_project(req: ProjectRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.memory.upsert_project(
                name=req.name,
                status=req.status,
                workspace_folder=req.workspace_folder,
                summary=req.summary,
                account_id=req_account(request),
            ).model_dump()
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.post("/memory/projects/{name}/summary-correction")
    def correct_project_summary(name: str, req: ProjectSummaryCorrectionRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.memory.correct_project_summary(
                name, req.correction, account_id=req_account(request)
            ).model_dump()
        except KeyError as exc:
            raise HTTPException(404, "project_not_found") from exc
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.delete("/memory")
    def wipe_memory(request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        runtime.memory.delete_all_memory(account_id)
        retained_notes = runtime.notes_store.list_notes(account_id=account_id)
        return {
            "status": "wiped",
            "memory_removed": True,
            "retained": ["notes"] if retained_notes else [],
            "retention": (
                "Memory preferences were deleted. Notes stay until they are deleted separately."
                if retained_notes
                else "Memory preferences were deleted. No notes were stored for this account."
            ),
        }

    @app.get("/routines", response_model=list[Routine])
    def list_routines(request: Request) -> list[Routine]:
        account_id = req_account(request)
        return [routine for routine in runtime.memory.routines.values() if routine.account_id == account_id]

    @app.post("/routines/preview")
    def preview_routine(req: CreateRoutineRequest, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        return {
            "preview": True,
            "mutated": False,
            "account_id": account_id,
            "name": req.name,
            "cadence": req.trigger,
            "scope": req.command_template,
            "stop_condition": "pause or cancel before the next run",
            "enable_after_consent": True,
            "claims_running": False,
            "explanation": (
                "Preview only. The routine was not created and will not run until consent."
            ),
        }

    @app.post("/routines", response_model=Routine)
    def create_routine(req: CreateRoutineRequest, request: Request) -> Routine:
        try:
            return runtime.memory.create_routine(
                name=req.name,
                trigger=req.trigger,
                command_template=req.command_template,
                suggested_by_vayu=req.suggested_by_vayu,
                account_id=req_account(request),
            )
        except CredentialStorageForbiddenError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.patch("/routines/{routine_id}", response_model=Routine)
    def update_routine(routine_id: str, req: UpdateRoutineRequest, request: Request) -> Routine:
        try:
            return runtime.memory.update_routine_status(
                routine_id, req.status, account_id=req_account(request)
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.delete("/routines/{routine_id}")
    def delete_routine(routine_id: str, request: Request) -> dict[str, bool]:
        return {"deleted": runtime.memory.delete_routine(routine_id, account_id=req_account(request))}

    def _owned_routine(routine_id: str, account_id: str):
        routine = runtime.memory.routines.get(routine_id)
        if routine is None or routine.account_id != account_id:
            raise HTTPException(404, "routine_not_found")
        return routine

    def _active_run(routine_id: str, account_id: str) -> dict[str, Any] | None:
        for item in routine_runs.values():
            if (
                item.get("routine_id") == routine_id
                and item.get("account_id") == account_id
                and item.get("status") in {"prepared", "failed", "cancelled"}
            ):
                return item
        return None

    def _finish_routine_run(record: dict[str, Any]) -> dict[str, Any]:
        draft = _routine_draft_path(str(record["account_id"]), str(record["routine_id"]), str(record["slot"]))
        if draft.exists():
            record["status"] = "completed"
            record["artifact"] = str(draft.name)
            record["duplicate"] = True
            return record
        draft.write_text(str(record.get("prepared_text") or ""), encoding="utf-8")
        record["status"] = "completed"
        record["artifact"] = draft.name
        record["duplicate"] = False
        record["completed_at"] = datetime.now(UTC).isoformat()
        return record

    @app.post("/routines/tick")
    def tick_routines(req: RoutineTickRequest, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        now_dt = _parse_now(req.now_utc)
        results: list[dict[str, Any]] = []
        for routine in list(runtime.memory.routines.values()):
            if routine.account_id != account_id or routine.status != RoutineStatus.ACTIVE:
                continue
            trigger = routine.trigger.strip().lower()
            if not trigger.startswith("daily "):
                continue
            hhmm = trigger.split(" ", 1)[1]
            slot = f"{now_dt.date().isoformat()}T{hhmm}"
            with routine_run_lock:
                prior = [
                    item
                    for item in routine_runs.values()
                    if item.get("routine_id") == routine.routine_id and item.get("slot") == slot
                ]
                completed = next((item for item in prior if item.get("status") == "completed"), None)
                if completed is not None:
                    results.append(
                        {
                            "routine_id": routine.routine_id,
                            "run_id": completed["run_id"],
                            "status": "completed",
                            "duplicate": True,
                            "artifact": completed.get("artifact"),
                        }
                    )
                    continue
                failed = next((item for item in prior if item.get("status") == "failed"), None)
                due_now = now_dt.strftime("%H:%M") == hhmm
                if failed is not None:
                    retry_at = _parse_now(str(failed["retry_at"]))
                    if now_dt < retry_at:
                        results.append(
                            {
                                "routine_id": routine.routine_id,
                                "run_id": failed["run_id"],
                                "status": "failed",
                                "error": "source_unavailable",
                                "retry_at": failed["retry_at"],
                                "waiting": True,
                                "artifact": None,
                            }
                        )
                        continue
                elif not due_now:
                    continue
                run_id = failed["run_id"] if failed is not None else f"rrn_{uuid.uuid4().hex[:10]}"
                record = failed or {
                    "run_id": run_id,
                    "routine_id": routine.routine_id,
                    "account_id": account_id,
                    "slot": slot,
                    "attempts": 0,
                    "cancel_requested": False,
                }
                record["attempts"] = int(record.get("attempts") or 0) + 1
                record["source_path"] = req.source_path
                record["deadline_utc"] = (
                    now_dt.timestamp() + req.deadline_seconds
                )
                record["deadline_utc"] = datetime.fromtimestamp(
                    float(record["deadline_utc"]), UTC
                ).isoformat()
                source = _routine_source(account_id, req.source_path)
                if not source.is_file():
                    record["status"] = "failed"
                    record["error"] = "source_unavailable"
                    record["prepared_text"] = None
                    record["artifact"] = None
                    record["retry_at"] = datetime.fromtimestamp(now_dt.timestamp() + 60, UTC).isoformat()
                    routine_runs[run_id] = record
                    _save_routine_runs()
                    results.append(
                        {
                            "routine_id": routine.routine_id,
                            "run_id": run_id,
                            "status": "failed",
                            "error": "source_unavailable",
                            "retry_at": record["retry_at"],
                            "waiting": False,
                            "artifact": None,
                            "completed": False,
                        }
                    )
                    continue
                record["status"] = "prepared"
                record["error"] = None
                record["prepared_text"] = source.read_text(encoding="utf-8")
                record["cancel_requested"] = False
                routine_runs[run_id] = record
                _save_routine_runs()
            if os.environ.get("VAYU_PAUSE_AFTER_ROUTINE_PREPARE") == "1":
                results.append(
                    {
                        "routine_id": routine.routine_id,
                        "run_id": run_id,
                        "status": "prepared",
                        "artifact": None,
                        "completed": False,
                    }
                )
                continue
            with routine_run_lock:
                record = routine_runs[run_id]
                routine_now = runtime.memory.routines.get(routine.routine_id)
                if (
                    record.get("cancel_requested")
                    or record.get("status") == "cancelled"
                    or routine_now is None
                    or routine_now.status != RoutineStatus.ACTIVE
                ):
                    record["status"] = "cancelled"
                    record["artifact"] = None
                    _save_routine_runs()
                    results.append(
                        {
                            "routine_id": routine.routine_id,
                            "run_id": run_id,
                            "status": "cancelled",
                            "artifact": None,
                            "completed": False,
                        }
                    )
                    continue
                finished = _finish_routine_run(record)
                _save_routine_runs()
                results.append(
                    {
                        "routine_id": routine.routine_id,
                        "run_id": run_id,
                        "status": finished["status"],
                        "artifact": finished.get("artifact"),
                        "duplicate": finished.get("duplicate"),
                        "completed": True,
                    }
                )
        return {"now_utc": now_dt.isoformat(), "runs": results}

    @app.post("/routines/{routine_id}/run/cancel")
    def cancel_routine_run(routine_id: str, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        _owned_routine(routine_id, account_id)
        with routine_run_lock:
            record = _active_run(routine_id, account_id)
            if record is None:
                raise HTTPException(404, "routine_run_not_found")
            if record.get("status") == "completed":
                return {"run_id": record["run_id"], "status": "completed", "cancelled": False}
            record["cancel_requested"] = True
            if record.get("status") in {"prepared", "failed"}:
                record["status"] = "cancelled"
                record["artifact"] = None
            _save_routine_runs()
            return {
                "run_id": record["run_id"],
                "status": record["status"],
                "cancelled": True,
                "artifact": None,
            }

    @app.post("/routines/{routine_id}/run/resume")
    def resume_routine_run(routine_id: str, req: RoutineResumeRequest, request: Request) -> dict[str, Any]:
        account_id = req_account(request)
        routine = _owned_routine(routine_id, account_id)
        now_dt = _parse_now(req.now_utc)
        with routine_run_lock:
            record = None
            for item in routine_runs.values():
                if item.get("routine_id") == routine_id and item.get("account_id") == account_id:
                    record = item
            if record is None:
                raise HTTPException(404, "routine_run_not_found")
            if record.get("status") == "cancelled":
                return {
                    "run_id": record["run_id"],
                    "status": "cancelled",
                    "artifact": None,
                    "resumed": False,
                }
            if record.get("status") == "completed":
                return {
                    "run_id": record["run_id"],
                    "status": "completed",
                    "artifact": record.get("artifact"),
                    "duplicate": True,
                    "resumed": False,
                }
            deadline = _parse_now(str(record["deadline_utc"]))
            if now_dt > deadline:
                raise HTTPException(409, "routine_deadline_expired")
            if routine.status != RoutineStatus.ACTIVE:
                raise HTTPException(409, "routine_not_active")
            if record.get("status") != "prepared":
                raise HTTPException(409, "routine_run_not_prepared")
            finished = _finish_routine_run(record)
            _save_routine_runs()
            return {
                "run_id": finished["run_id"],
                "status": finished["status"],
                "artifact": finished.get("artifact"),
                "duplicate": finished.get("duplicate"),
                "resumed": True,
            }

    def _external_form_error(exc: ExternalFormError):
        if exc.preview is not None:
            return JSONResponse(status_code=409, content={"detail": str(exc), "preview": exc.preview})
        raise HTTPException(409, str(exc)) from exc

    @app.post("/forms/external/preview")
    def preview_external_form(req: ExternalFormPreviewRequest, request: Request) -> dict[str, Any]:
        try:
            return runtime.external_forms.preview(
                account_id=req_account(request),
                recipient=req.recipient,
                contents=req.contents,
                ttl_seconds=req.ttl_seconds,
            )
        except ExternalFormError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/forms/external/revise")
    def revise_external_form(req: ExternalFormReviseRequest, request: Request):
        try:
            return runtime.external_forms.revise(
                account_id=req_account(request),
                plan_id=req.plan_id,
                recipient=req.recipient,
                contents=req.contents,
                ttl_seconds=req.ttl_seconds,
            )
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ExternalFormError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/forms/external/submit")
    def submit_external_form(req: ExternalFormSubmitRequest, request: Request):
        try:
            return runtime.external_forms.submit(
                account_id=req_account(request),
                plan_id=req.plan_id,
                approval_id=req.approval_id,
                approval_digest=req.approval_digest,
            )
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ExternalFormError as exc:
            return _external_form_error(exc)

    @app.post("/forms/external/cancel")
    def cancel_external_form(req: ExternalFormPlanRequest, request: Request):
        try:
            return runtime.external_forms.cancel(account_id=req_account(request), plan_id=req.plan_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ExternalFormError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/forms/external/resume")
    def resume_external_form(req: ExternalFormPlanRequest, request: Request):
        try:
            return runtime.external_forms.resume(account_id=req_account(request), plan_id=req.plan_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc

    @app.get("/forms/external/outbox")
    def external_form_outbox(request: Request) -> dict[str, Any]:
        return runtime.external_forms.outbox(account_id=req_account(request))

    @app.get("/permissions")
    def list_permissions(request: Request) -> list[dict[str, Any]]:
        app.state.require_owner(request)
        account = request.query_params.get("account_id") or "owner"
        return [p.model_dump() for p in runtime.memory.grants_for(account).values()]

    @app.patch("/permissions/{permission_id}")
    def update_permission(
        permission_id: str, req: UpdatePermissionRequest, request: Request
    ) -> dict[str, Any]:
        app.state.require_owner(request)
        account = req.account_id or "owner"
        try:
            saved = runtime.memory.set_permission(
                permission_id,
                req.granted,
                account_id=account,
                expires_at=req.expires_at,
                device_id=req.device_id,
                set_expiry="expires_at" in req.model_fields_set,
                set_device="device_id" in req.model_fields_set,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="invalid_expiry") from exc
        runtime.audit.record(
            session_id="permission",
            device=getattr(request.state, "device_id", "owner"),
            account_id="owner",
            action_type="permission.update",
            summary=f"{permission_id} granted {req.granted} for {account}",
            verdict=PolicyVerdict.ALLOW,
            risk_level=RiskLevel.MEDIUM,
            rule_id="permission.typed",
            outcome=AuditOutcome.EXECUTED,
            reason="owner_permission_decision",
            metadata={"permission_id": permission_id, "account_id": account, "granted": req.granted},
        )
        body = saved.model_dump()
        body["account_id"] = account
        return body

    return app


app = create_app()
