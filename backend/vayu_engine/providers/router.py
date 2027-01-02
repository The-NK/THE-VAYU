"""Capability-aware AI provider orchestration with error classification and cooldowns.

Guarantees:
- No credentials are ever logged, returned in responses, or bundled in clients.
- Defaults to `deterministic_local` (zero external network egress).
- Classifies 401, 403, 404, 429 (with Retry-After), shared project/model quota exhaustion,
  503 overload, timeouts, and malformed structured plans without retry storms.
"""

from __future__ import annotations

import json
import os
import random
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel, Field, ValidationError


class ProviderErrorKind(str, Enum):
    NONE = "none"
    NOT_CONFIGURED = "not_configured"
    NOT_IMPLEMENTED = "not_implemented"
    INVALID_CREDENTIALS = "invalid_credentials"
    ENTITLEMENT_DENIED = "entitlement_denied"
    RATE_LIMITED = "rate_limited"
    QUOTA_EXHAUSTED = "quota_exhausted"
    SERVICE_UNAVAILABLE = "service_unavailable"
    TIMEOUT = "timeout"
    MALFORMED_RESPONSE = "malformed_response"
    UNSUPPORTED_MODEL = "unsupported_model"


class StructuredStepSchema(BaseModel):
    model_config = {"extra": "forbid"}
    action_type: str = Field(min_length=1, max_length=64)
    summary: str = Field(min_length=1, max_length=300)
    target_app: str | None = Field(default=None, max_length=120)
    recipient: str | None = Field(default=None, max_length=120)
    target_path: str | None = Field(default=None, max_length=240)
    parameters: dict[str, Any] = Field(default_factory=dict)


class StructuredPlanSchema(BaseModel):
    model_config = {"extra": "forbid"}
    steps: list[StructuredStepSchema] = Field(min_length=1, max_length=5)


@dataclass
class ProviderCheckResult:
    provider: str
    model: str
    ok: bool
    status: str
    error_kind: ProviderErrorKind
    message: str
    latency_ms: float
    retry_after_seconds: int | None = None
    attempts: int = 1
    configuration: str = "not_checked"
    authentication: str = "not_checked"
    entitlement: str = "not_checked"
    inference: str = "not_run"
    task_quality: str = "not_run"
    discoverability: str = "not_checked"
    modality: str = "not_checked"


@dataclass
class BucketState:
    cooldown_until: float = 0.0
    last_error_kind: ProviderErrorKind = ProviderErrorKind.NONE
    call_count: int = 0
    error_count: int = 0
    latencies_ms: deque[float] = field(default_factory=lambda: deque(maxlen=50))


@dataclass
class ModelSpec:
    model_id: str
    provider: str
    label: str
    capabilities: list[str]
    cost_tier: str
    est_cost_per_1k_tokens_usd: float
    egress: str
    enabled: bool = True
    configured: bool = False
    supports_vision: bool = False
    supports_tools: bool = True
    max_context_tokens: int = 32768
    metadata_source: str = "static_catalog"
    metadata_recorded_at: str = "2026-12-31T00:00:00+00:00"
    capability_verification: str = "unverified"
    schema_support: str = "unverified"
    license: str = "unspecified"
    quota: str = "not measured"


@dataclass
class BudgetConfig:
    monthly_limit_usd: float = 25.0
    per_task_limit_usd: float = 0.50
    alert_threshold_pct: int = 80
    hard_stop: bool = False
    preview_threshold_usd: float = 0.01
    daily_limit_usd: float = 5.0
    paid_fallback_authorized: bool = False


ALLOWED_PLAN_ACTIONS = frozenset(
    {
        "list_events",
        "list_files",
        "read_file",
        "create_note",
        "delete_file",
        "organize_files",
        "create_event",
        "delete_event",
        "send_message",
        "browse_research",
        "open_app",
        "calculate",
        "analyze_document",
        "generate_artifact",
        "inspect_code",
    }
)


def _default_catalog(active_provider: str, api_key_configured: bool) -> dict[str, ModelSpec]:
    return {
        "vayu-local-rules-v1": ModelSpec(
            model_id="vayu-local-rules-v1",
            provider="deterministic_local",
            label="Local Deterministic Engine",
            capabilities=["text", "planning", "tools", "offline"],
            cost_tier="free",
            est_cost_per_1k_tokens_usd=0.0,
            egress="local_only",
            enabled=True,
            configured=True,
            metadata_source="local_runtime",
            capability_verification="local_rules",
            schema_support="local_calculator",
            supports_vision=False,
            supports_tools=True,
            max_context_tokens=16384,
            license="local deterministic rules; no third-party model weights",
            quota="local runtime; no provider quota",
        ),
        "gpt-4o-mini": ModelSpec(
            model_id="gpt-4o-mini",
            provider="openai_compatible",
            label="GPT-4o mini (Cloud)",
            capabilities=["text", "planning", "tools", "vision"],
            cost_tier="low",
            est_cost_per_1k_tokens_usd=0.0003,
            egress="cloud",
            enabled=False,
            configured=(active_provider == "openai_compatible" and api_key_configured),
            supports_vision=True,
            supports_tools=True,
            max_context_tokens=128000,
            license="provider terms; license not independently verified",
            quota="owner account quota; not measured",
        ),
        "gemini-2.5-flash": ModelSpec(
            model_id="gemini-2.5-flash",
            provider="gemini",
            label="Gemini 2.5 Flash (Cloud)",
            capabilities=["text", "planning", "tools", "vision"],
            cost_tier="low",
            est_cost_per_1k_tokens_usd=0.00025,
            egress="cloud",
            enabled=False,
            configured=(active_provider == "gemini" and api_key_configured),
            supports_vision=True,
            supports_tools=True,
            max_context_tokens=1000000,
            license="provider terms; license not independently verified",
            quota="owner account quota; not measured",
        ),
    }


class ProviderRouter:
    """Manages provider capability metadata, error classification, cooldowns, quotas, and spend."""

    def __init__(
        self,
        *,
        active_provider: str = "deterministic_local",
        active_model: str = "vayu-local-rules-v1",
        api_key_configured: bool = False,
        project_id: str = "local",
    ) -> None:
        self.active_provider = active_provider or "deterministic_local"
        self.active_model = active_model or (
            "vayu-local-rules-v1" if self.active_provider == "deterministic_local" else "unset"
        )
        self.api_key_configured = api_key_configured
        self.project_id = project_id
        self._vault: Any = None
        self._buckets: dict[str, BucketState] = {}
        self._project_cooldowns: dict[str, float] = {}
        self._project_inflight: dict[str, int] = {}
        self.max_concurrency_per_project: int = 4
        self.error_counts: dict[str, int] = {}
        self.catalog: dict[str, ModelSpec] = _default_catalog(
            self.active_provider, self.api_key_configured
        )
        self.fallback_order: list[str] = ["vayu-local-rules-v1"]
        self.budget = BudgetConfig()
        self._spend_previews: dict[str, dict[str, Any]] = {}
        self._configured_providers: set[str] = {"deterministic_local"}
        self._disabled_providers: set[str] = set()
        self._disabled_categories: set[str] = set()
        self._last_checks: dict[str, ProviderCheckResult] = {}
        self._estimated_spend_usd: float = 0.0
        self._estimated_tokens: int = 0
        self._usage_events: deque[dict[str, Any]] = deque(maxlen=200)
        self._model_events: deque[dict[str, Any]] = deque(maxlen=50)
        self._privacy: dict[str, str] = {}
        self._response_stages: dict[str, dict[str, Any]] = {}
        self._discovered: dict[str, dict[str, Any]] = {}
        self.last_route_blocker: dict[str, Any] | None = None
        self._daily_spend_usd: float = 0.0
        self._reserved_usd: float = 0.0
        self._reservations: dict[str, dict[str, Any]] = {}
        self._budget_lock = threading.RLock()
        self._spend_path: Path | None = None
        self._spend_fernet: Fernet | None = None
        self._spend_load_error: str | None = None
        self._usage_breakdown: dict[str, int | None] = {
            "input_tokens": None,
            "output_tokens": None,
            "cache_tokens": None,
            "tool_tokens": None,
        }

    def attach_spend_store(self, path: Path, fernet: Fernet) -> None:
        self._spend_path = path
        self._spend_fernet = fernet
        self._load_spend()

    def _spend_payload(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "budget": {
                "monthly_limit_usd": self.budget.monthly_limit_usd,
                "per_task_limit_usd": self.budget.per_task_limit_usd,
                "alert_threshold_pct": self.budget.alert_threshold_pct,
                "hard_stop": self.budget.hard_stop,
                "preview_threshold_usd": self.budget.preview_threshold_usd,
                "daily_limit_usd": self.budget.daily_limit_usd,
                "paid_fallback_authorized": self.budget.paid_fallback_authorized,
            },
            "estimated_spend_usd": self._estimated_spend_usd,
            "estimated_tokens": self._estimated_tokens,
            "daily_spend_usd": self._daily_spend_usd,
            "reserved_usd": self._reserved_usd,
            "reservations": self._reservations,
            "usage_breakdown": self._usage_breakdown,
        }

    def _load_spend(self) -> None:
        if self._spend_path is None or self._spend_fernet is None or not self._spend_path.exists():
            return
        try:
            raw = self._spend_fernet.decrypt(self._spend_path.read_bytes())
            payload = json.loads(raw.decode("utf-8"))
        except (InvalidToken, ValueError, OSError) as exc:
            self._spend_load_error = "spend_ledger_unreadable"
            raise RuntimeError("spend_ledger_unreadable") from exc
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            self._spend_load_error = "spend_ledger_unreadable"
            raise RuntimeError("spend_ledger_unreadable")
        budget = payload.get("budget") or {}
        if isinstance(budget, dict):
            for key in (
                "monthly_limit_usd",
                "per_task_limit_usd",
                "alert_threshold_pct",
                "hard_stop",
                "preview_threshold_usd",
                "daily_limit_usd",
                "paid_fallback_authorized",
            ):
                if key in budget:
                    setattr(self.budget, key, budget[key])
        self._estimated_spend_usd = float(payload.get("estimated_spend_usd") or 0.0)
        self._estimated_tokens = int(payload.get("estimated_tokens") or 0)
        self._daily_spend_usd = float(payload.get("daily_spend_usd") or 0.0)
        self._reserved_usd = float(payload.get("reserved_usd") or 0.0)
        reservations = payload.get("reservations") or {}
        self._reservations = reservations if isinstance(reservations, dict) else {}
        breakdown = payload.get("usage_breakdown") or {}
        if isinstance(breakdown, dict):
            for key in self._usage_breakdown:
                if key in breakdown:
                    self._usage_breakdown[key] = breakdown[key]

    def _save_spend(self) -> None:
        if self._spend_path is None or self._spend_fernet is None:
            return
        if self._spend_load_error:
            raise RuntimeError(self._spend_load_error)
        self._spend_path.parent.mkdir(parents=True, exist_ok=True)
        encrypted = self._spend_fernet.encrypt(
            json.dumps(self._spend_payload(), sort_keys=True).encode("utf-8")
        )
        tmp = self._spend_path.with_suffix(".tmp")
        tmp.write_bytes(encrypted)
        os.replace(tmp, self._spend_path)

    def _bucket_key(self, provider: str, model: str, project_id: str | None = None) -> str:
        return f"{project_id or self.project_id}:{provider}:{model}"

    def _bucket(self, key: str) -> BucketState:
        if key not in self._buckets:
            self._buckets[key] = BucketState()
        return self._buckets[key]

    def record_latency(self, provider: str, model: str, latency_ms: float) -> None:
        b = self._bucket(self._bucket_key(provider, model))
        b.call_count += 1
        b.latencies_ms.append(round(latency_ms, 2))

    def classify_http_error(
        self,
        status_code: int,
        *,
        retry_after: int | None = None,
        quota_exhausted: bool = False,
        provider: str | None = None,
        model: str | None = None,
        project_id: str | None = None,
        quota_identity: str = "known",
    ) -> tuple[ProviderErrorKind, int | None, str]:
        prov = provider or self.active_provider
        mod = model or self.active_model
        proj = project_id or self.project_id
        b = self._bucket(self._bucket_key(prov, mod, proj))
        b.error_count += 1
        now = time.monotonic()

        if status_code == 401:
            kind = ProviderErrorKind.INVALID_CREDENTIALS
            msg = "Authentication failed. Verify server-side provider credentials."
            cooldown = None
        elif status_code == 403:
            kind = ProviderErrorKind.ENTITLEMENT_DENIED
            msg = "Provider entitlement denied. This is not a model failure or a routing success."
            cooldown = None
        elif status_code == 429 and quota_exhausted:
            kind = ProviderErrorKind.QUOTA_EXHAUSTED
            cooldown = max(retry_after or 3600, 60)
            b.cooldown_until = now + cooldown
            # Propagate shared project cooldown when quota identity is shared or unknown.
            if proj:
                self._project_cooldowns[proj] = max(
                    self._project_cooldowns.get(proj, 0.0), now + cooldown
                )
            if quota_identity == "unknown":
                self._project_cooldowns[f"unknown:{prov}"] = max(
                    self._project_cooldowns.get(f"unknown:{prov}", 0.0), now + min(cooldown, 300)
                )
            msg = "Shared project/model quota exhausted. Task preserved; avoid retrying until cooldown ends."
        elif status_code == 429:
            kind = ProviderErrorKind.RATE_LIMITED
            cooldown = max(retry_after or 30, 1)
            b.cooldown_until = now + cooldown
            if quota_identity == "unknown":
                self._project_cooldowns[f"unknown:{prov}"] = max(
                    self._project_cooldowns.get(f"unknown:{prov}", 0.0), now + cooldown
                )
            elif proj and proj != "local":
                self._project_cooldowns[proj] = max(
                    self._project_cooldowns.get(proj, 0.0), now + cooldown
                )
            msg = f"Rate limited by provider. Retry after {cooldown}s."
        elif status_code in (502, 503, 504):
            kind = ProviderErrorKind.SERVICE_UNAVAILABLE
            cooldown = max(retry_after or 5, 1)
            b.cooldown_until = now + cooldown
            msg = "Provider temporarily unavailable. Try again shortly."
        elif status_code == 408:
            kind = ProviderErrorKind.TIMEOUT
            cooldown = None
            msg = "Provider request timed out. Review task history before retrying."
        elif status_code == 404:
            kind = ProviderErrorKind.UNSUPPORTED_MODEL
            cooldown = None
            msg = "Provider reported an unsupported model. This is not an authentication failure."
        elif status_code == 400:
            kind = ProviderErrorKind.MALFORMED_RESPONSE
            cooldown = None
            msg = "Provider rejected the request as malformed. This is not an authentication failure."
        elif 500 <= status_code <= 599:
            kind = ProviderErrorKind.SERVICE_UNAVAILABLE
            cooldown = None
            msg = "Provider returned a server error. This is not an authentication failure."
        else:
            kind = ProviderErrorKind.MALFORMED_RESPONSE
            cooldown = None
            msg = "Provider returned an unclassified client error. This is not an authentication failure."

        if cooldown is not None:
            # Never retry earlier than the provider wait. Add a small bounded jitter.
            span = min(5, max(1, cooldown // 10))
            cooldown = cooldown + random.randint(0, span)

        b.last_error_kind = kind
        self.error_counts[kind.value] = self.error_counts.get(kind.value, 0) + 1
        return kind, cooldown, msg

    def is_in_cooldown(
        self,
        provider: str | None = None,
        model: str | None = None,
        project_id: str | None = None,
        quota_identity: str = "known",
    ) -> tuple[bool, int]:
        prov = provider or self.active_provider
        mod = model or self.active_model
        proj = project_id or self.project_id
        now = time.monotonic()
        rem = 0.0
        b = self._buckets.get(self._bucket_key(prov, mod, proj))
        if b:
            rem = max(rem, b.cooldown_until - now)
        if proj and proj in self._project_cooldowns:
            rem = max(rem, self._project_cooldowns[proj] - now)
        if quota_identity == "unknown" and f"unknown:{prov}" in self._project_cooldowns:
            rem = max(rem, self._project_cooldowns[f"unknown:{prov}"] - now)
        if rem > 0:
            return True, int(rem) + 1
        return False, 0

    def try_acquire_project_slot(self, project_id: str) -> bool:
        cur = self._project_inflight.get(project_id, 0)
        if cur >= self.max_concurrency_per_project:
            return False
        self._project_inflight[project_id] = cur + 1
        return True

    def release_project_slot(self, project_id: str) -> None:
        cur = self._project_inflight.get(project_id, 0)
        self._project_inflight[project_id] = max(0, cur - 1)

    def check_connection(
        self,
        *,
        provider: str | None = None,
        simulated_status: int | None = None,
        retry_after: int | None = None,
        quota_exhausted: bool = False,
    ) -> ProviderCheckResult:
        """Perform a minimal, redacted connection check without logging secrets."""
        start = time.perf_counter()
        target = (provider or self.active_provider).strip().lower()
        model = self._model_for_provider(target)
        configured = self.provider_configured(target)
        discoverability, modality = self._reported_capability(target)

        if target in {"tavily", "brave"}:
            discoverability, modality = self._reported_capability(target)
            if simulated_status is not None and simulated_status >= 400:
                project_id, quota_identity = self._quota_scope(target)
                kind, cooldown, msg = self.classify_http_error(
                    simulated_status,
                    retry_after=retry_after,
                    quota_exhausted=quota_exhausted,
                    provider=target,
                    model=model,
                    project_id=project_id,
                    quota_identity=quota_identity,
                )
                authentication = (
                    "failed" if kind == ProviderErrorKind.INVALID_CREDENTIALS else "not_checked"
                )
                entitlement = "denied" if kind == ProviderErrorKind.ENTITLEMENT_DENIED else "not_checked"
                result = ProviderCheckResult(
                    provider=target,
                    model="not_set",
                    ok=False,
                    status=kind.value,
                    error_kind=kind,
                    message=msg,
                    latency_ms=round((time.perf_counter() - start) * 1000, 2),
                    retry_after_seconds=cooldown,
                    attempts=1,
                    configuration="configured" if configured else "not_configured",
                    authentication=authentication,
                    entitlement=entitlement,
                    inference="not_run",
                    discoverability=discoverability,
                    modality=modality,
                )
                self._last_checks[target] = result
                return result
            if not configured:
                result = ProviderCheckResult(
                    provider=target,
                    model="not_set",
                    ok=False,
                    status="not_configured",
                    error_kind=ProviderErrorKind.NOT_CONFIGURED,
                    message="No server-side search key configured for this provider.",
                    latency_ms=round((time.perf_counter() - start) * 1000, 2),
                    configuration="not_configured",
                    authentication="not_checked",
                    entitlement="not_checked",
                    inference="not_run",
                    discoverability=discoverability,
                    modality=modality,
                )
                self._last_checks[target] = result
                return result
            result = ProviderCheckResult(
                provider=target,
                model="not_set",
                ok=False,
                status="configured_unverified",
                error_kind=ProviderErrorKind.NONE,
                message="Search key is present. No live search was executed.",
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
                configuration="configured",
                authentication="not_checked",
                entitlement="not_checked",
                inference="not_run",
                discoverability=discoverability,
                modality=modality,
            )
            self._last_checks[target] = result
            return result

        if target in {"anthropic", "openrouter", "groq", "xai", "mistral"}:
            result = ProviderCheckResult(
                provider=target,
                model="not_set",
                ok=False,
                status="not_implemented",
                error_kind=ProviderErrorKind.NOT_IMPLEMENTED,
                message="This provider has no adapter. A key would not enable inference.",
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
                configuration="not_implemented",
                authentication="not_implemented",
                entitlement="not_implemented",
                inference="not_implemented",
                task_quality="not_run",
                discoverability="not_implemented",
                modality="not_implemented",
            )
            self._last_checks[target] = result
            return result

        if target == "deterministic_local" and simulated_status is None:
            latency = round((time.perf_counter() - start) * 1000, 2)
            self.record_latency(target, self.active_model, latency)
            result = ProviderCheckResult(
                provider=target,
                model=model,
                ok=True,
                status="ok",
                error_kind=ProviderErrorKind.NONE,
                message="Local deterministic engine is ready. Zero external API egress.",
                latency_ms=latency,
                configuration="configured",
                authentication="not_applicable",
                entitlement="not_applicable",
                inference="local_rules",
                task_quality="not_run",
                discoverability=discoverability,
                modality=modality,
            )
            self._last_checks[target] = result
            return result

        project_id, quota_identity = self._quota_scope(target)
        cooling, rem = self.is_in_cooldown(
            target, model, project_id=project_id, quota_identity=quota_identity
        )
        if cooling and simulated_status is None:
            result = ProviderCheckResult(
                provider=target,
                model=model,
                ok=False,
                status="cooldown",
                error_kind=ProviderErrorKind.RATE_LIMITED,
                message=f"Provider is in cooldown for {rem}s to avoid retry storms.",
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
                retry_after_seconds=rem,
                attempts=0,
                configuration="configured" if configured else "not_configured",
                authentication="not_checked",
                entitlement="not_checked",
                inference="not_run",
                discoverability=discoverability,
                modality=modality,
            )
            self._last_checks[target] = result
            return result

        if target != "deterministic_local" and not configured and simulated_status is None:
            result = ProviderCheckResult(
                provider=target,
                model=model,
                ok=False,
                status="not_configured",
                error_kind=ProviderErrorKind.NOT_CONFIGURED,
                message="No server-side API key configured for this provider.",
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
                configuration="not_configured",
                authentication="not_checked",
                entitlement="not_checked",
                inference="not_run",
                discoverability=discoverability,
                modality=modality,
            )
            self._last_checks[target] = result
            return result

        if simulated_status is not None and simulated_status >= 400:
            project_id, quota_identity = self._quota_scope(target)
            kind, cooldown, msg = self.classify_http_error(
                simulated_status,
                retry_after=retry_after,
                quota_exhausted=quota_exhausted,
                provider=target,
                model=model,
                project_id=project_id,
                quota_identity=quota_identity,
            )
            authentication = "failed" if kind == ProviderErrorKind.INVALID_CREDENTIALS else "not_checked"
            entitlement = "denied" if kind == ProviderErrorKind.ENTITLEMENT_DENIED else "not_checked"
            result = ProviderCheckResult(
                provider=target,
                model=model,
                ok=False,
                status=kind.value,
                error_kind=kind,
                message=msg,
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
                retry_after_seconds=cooldown,
                attempts=1,
                configuration="configured" if configured else "not_configured",
                authentication=authentication,
                entitlement=entitlement,
                inference="not_run",
                discoverability=discoverability,
                modality=modality,
            )
            if kind == ProviderErrorKind.INVALID_CREDENTIALS and self._vault is not None:
                self._vault.disable_enabled_provider(target)
                self.sync_configured_from_vault(self._vault)
            self._last_checks[target] = result
            return result

        if target != "deterministic_local" and not configured:
            result = ProviderCheckResult(
                provider=target,
                model=model,
                ok=False,
                status="not_configured",
                error_kind=ProviderErrorKind.NOT_CONFIGURED,
                message="No server-side API key configured for this provider.",
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
                configuration="not_configured",
                authentication="not_checked",
                entitlement="not_checked",
                inference="not_run",
                discoverability=discoverability,
                modality=modality,
            )
            self._last_checks[target] = result
            return result

        if target != "deterministic_local":
            spec = self.catalog.get(model)
            estimate = 0.0 if spec is None else float(spec.est_cost_per_1k_tokens_usd)
            allowed, reason = self.authorize_spend(estimate)
            if not allowed:
                result = ProviderCheckResult(
                    provider=target,
                    model=model,
                    ok=False,
                    status="budget_exceeded",
                    error_kind=ProviderErrorKind.NONE,
                    message=reason,
                    latency_ms=round((time.perf_counter() - start) * 1000, 2),
                    configuration="configured",
                    authentication="not_checked",
                    entitlement="not_checked",
                    inference="not_run",
                    discoverability=discoverability,
                    modality=modality,
                )
                self._last_checks[target] = result
                return result

        latency = round((time.perf_counter() - start) * 1000, 2)
        self.record_latency(target, model, latency)
        result = ProviderCheckResult(
            provider=target,
            model=model,
            ok=False,
            status="configured_unverified",
            error_kind=ProviderErrorKind.NONE,
            message="Provider key is present. No live inference was executed.",
            latency_ms=latency,
            configuration="configured",
            authentication="not_checked",
            entitlement="not_checked",
            inference="not_run",
            discoverability=discoverability,
            modality=modality,
        )
        self._last_checks[target] = result
        return result

    def validate_structured_plan(self, raw_payload: str) -> StructuredPlanSchema:
        """Strictly validate model-produced plan JSON and reject unknown tools."""
        try:
            data = json.loads(raw_payload)
            plan = StructuredPlanSchema.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as exc:
            self.error_counts[ProviderErrorKind.MALFORMED_RESPONSE.value] = (
                self.error_counts.get(ProviderErrorKind.MALFORMED_RESPONSE.value, 0) + 1
            )
            raise ValueError("Malformed structured plan rejected before execution.") from exc
        for step in plan.steps:
            if step.action_type.lower() not in ALLOWED_PLAN_ACTIONS:
                self.error_counts[ProviderErrorKind.MALFORMED_RESPONSE.value] = (
                    self.error_counts.get(ProviderErrorKind.MALFORMED_RESPONSE.value, 0) + 1
                )
                raise ValueError(f"Unknown or disallowed tool '{step.action_type}' rejected.")
        return plan

    def latency_summary(self, provider: str | None = None, model: str | None = None) -> dict[str, Any]:
        key = self._bucket_key(provider or self.active_provider, model or self.active_model)
        b = self._buckets.get(key)
        if not b or not b.latencies_ms:
            return {"samples": 0, "p50_ms": None, "p95_ms": None, "calls": b.call_count if b else 0}
        ordered = sorted(b.latencies_ms)
        n = len(ordered)
        p50 = ordered[n // 2]
        p95 = ordered[min(n - 1, int(n * 0.95))]
        return {"samples": n, "p50_ms": p50, "p95_ms": p95, "calls": b.call_count}

    def _reported_capability(self, provider: str) -> tuple[str, str]:
        if provider == "deterministic_local":
            return "local", "text"
        if provider == "nvidia":
            return "discovery_only", "not_checked"
        if provider in {"tavily", "brave"}:
            return "search_only", "search_unverified"
        spec = self.catalog.get(self._model_for_provider(provider))
        if spec is None:
            return "not_checked", "not_checked"
        modality = "catalog_text_and_vision_unverified" if spec.supports_vision else "catalog_text_unverified"
        return "catalog_only", modality

    def provider_configured(self, provider: str) -> bool:
        target = provider.strip().lower()
        if target == "deterministic_local":
            return True
        if target in {"openai", "openai_compatible"}:
            return bool(
                self._configured_providers.intersection({"openai", "openai_compatible"})
                or (self.active_provider in {"openai", "openai_compatible"} and self.api_key_configured)
            )
        return target in self._configured_providers or (
            self.active_provider == target and self.api_key_configured
        )

    def documented_context_limit(self) -> dict[str, Any]:
        """Return the active model's catalog context limit. Missing models stay undocumented."""
        spec = self.catalog.get(self.active_model)
        if spec is None:
            return {
                "model_id": self.active_model,
                "max_context_tokens": None,
                "metadata_source": "undocumented",
            }
        return {
            "model_id": spec.model_id,
            "max_context_tokens": spec.max_context_tokens,
            "metadata_source": spec.metadata_source,
        }

    def _model_for_provider(self, provider: str) -> str:
        if provider == "deterministic_local":
            return "vayu-local-rules-v1"
        if self.active_provider == provider and self.active_model:
            return self.active_model
        for spec in self.catalog.values():
            if spec.provider == provider:
                return spec.model_id
        return "not_set"

    def _provider_row(self, provider_id: str, label: str, egress: str) -> dict[str, Any]:
        configured = self.provider_configured(provider_id)
        last = self._last_checks.get(provider_id)
        local = provider_id == "deterministic_local"
        discoverability, modality = self._reported_capability(provider_id)
        if local:
            status = "available"
        elif not configured:
            status = "not_configured"
        elif last and last.status not in {"ok", "configured"}:
            status = last.status
        else:
            status = "configured_unverified"
        return {
            "id": provider_id,
            "label": label,
            "model": self._model_for_provider(provider_id),
            "status": status,
            "egress": egress,
            "configured": configured,
            "configuration": "configured" if configured else "not_configured",
            "discoverability": discoverability,
            "authentication": "not_applicable" if local else (last.authentication if last else "not_checked"),
            "entitlement": "not_applicable" if local else (last.entitlement if last else "not_checked"),
            "inference": "local_rules" if local else "not_run",
            "modality": modality,
            "task_quality": "not_run",
            "last_check_status": None if last is None else last.status,
        }

    def status_snapshot(self) -> dict[str, Any]:
        cooling, rem = self.is_in_cooldown(
            self.active_provider,
            self.active_model,
            project_id=self._quota_scope(self.active_provider)[0],
            quota_identity=self._quota_scope(self.active_provider)[1],
        )
        providers = [
            self._provider_row("deterministic_local", "Local Deterministic Engine", "local_only"),
            self._provider_row("openai_compatible", "OpenAI-Compatible API", "cloud"),
            self._provider_row("gemini", "Google Gemini API", "cloud"),
            self._provider_row("nvidia", "NVIDIA API", "cloud"),
            self._provider_row("tavily", "Tavily Web Search API", "cloud"),
            self._provider_row("brave", "Brave Web Search API", "cloud"),
        ]
        for missing, label in (
            ("anthropic", "Anthropic API"),
            ("openrouter", "OpenRouter API"),
            ("groq", "groq"),
            ("xai", "xai"),
            ("mistral", "mistral"),
        ):
            providers.append(
                {
                    "id": missing,
                    "label": label,
                    "model": "not_set",
                    "status": "not_implemented",
                    "egress": "cloud",
                    "configured": self.provider_configured(missing),
                    "configuration": "not_implemented",
                    "discoverability": "not_implemented",
                    "authentication": "not_implemented",
                    "entitlement": "not_implemented",
                    "inference": "not_implemented",
                    "modality": "not_implemented",
                    "task_quality": "not_run",
                }
            )
        return {
            "active_provider": self.active_provider,
            "active_model": self.active_model,
            "credentials_configured": self.api_key_configured,
            "in_cooldown": cooling,
            "cooldown_remaining_seconds": rem,
            "latency": self.latency_summary(),
            "error_counts": dict(self.error_counts),
            "providers": providers,
            "last_route_blocker": self.last_route_blocker,
        }

    def _quota_scope(self, provider: str) -> tuple[str, str]:
        vault = self._vault
        if vault is not None and hasattr(vault, "quota_scope"):
            return vault.quota_scope(provider)
        return self.project_id, "known"

    def sync_configured_from_vault(self, vault: Any) -> None:
        self._vault = vault
        configured: set[str] = {"deterministic_local"}
        for spec in self.catalog.values():
            if spec.provider == "deterministic_local":
                spec.configured = True
                continue
            env_cfg = self.active_provider == spec.provider and self.api_key_configured
            vault_cfg = vault.has_enabled_provider(spec.provider)
            if spec.provider == "openai_compatible":
                vault_cfg = vault_cfg or vault.has_enabled_provider("openai")
            spec.configured = bool(env_cfg or vault_cfg)
            if spec.configured:
                configured.add(spec.provider)
        for provider in (
            "openai",
            "openai_compatible",
            "gemini",
            "anthropic",
            "nvidia",
            "openrouter",
            "tavily",
            "brave",
        ):
            if vault.has_enabled_provider(provider):
                configured.add(provider)
        if self.api_key_configured and self.active_provider != "deterministic_local":
            configured.add(self.active_provider)
        self._configured_providers = configured

    def _serialize_model(self, spec: ModelSpec, *, include_admin: bool = False) -> dict[str, Any]:
        item: dict[str, Any] = {
            "model_id": spec.model_id,
            "label": spec.label,
            "capabilities": list(spec.capabilities),
            "cost_tier": spec.cost_tier,
            "egress": spec.egress,
            "supports_vision": spec.supports_vision,
            "supports_tools": spec.supports_tools,
            "max_context_tokens": spec.max_context_tokens,
            "available": self._model_ready(spec),
            "metadata_source": spec.metadata_source,
            "metadata_recorded_at": spec.metadata_recorded_at,
            "capability_verification": spec.capability_verification,
            "schema_support": spec.schema_support,
            "license": spec.license,
            "quota": spec.quota,
        }
        if include_admin:
            item["provider"] = spec.provider
            item["enabled"] = spec.enabled
            item["configured"] = spec.configured
            item["provider_enabled"] = spec.provider not in self._disabled_providers
            item["category"] = spec.cost_tier
            item["category_enabled"] = spec.cost_tier not in self._disabled_categories
            item["est_cost_per_1k_tokens_usd"] = spec.est_cost_per_1k_tokens_usd
        return item

    def _model_ready(self, spec: ModelSpec) -> bool:
        if not spec.enabled or not spec.configured:
            return False
        if spec.provider in self._disabled_providers:
            return False
        return not (
            spec.cost_tier in self._disabled_categories and spec.provider != "deterministic_local"
        )

    def user_visible_catalog(self) -> list[dict[str, Any]]:
        """User-safe model list: enabled and configured only, zero admin metadata."""
        return [
            self._serialize_model(spec, include_admin=False)
            for spec in self.catalog.values()
            if self._model_ready(spec)
        ]

    def adapter_contracts(self) -> list[dict[str, Any]]:
        """One contract row per known provider. Unimplemented providers stay unsupported."""
        rows = [
            {
                "provider": "deterministic_local",
                "adapter": "local_rules",
                "supported": True,
                "authorized_inference": True,
                "inference": "local_rules",
            },
            {
                "provider": "openai_compatible",
                "adapter": "openai_compatible",
                "supported": True,
                "authorized_inference": False,
                "inference": "not_run",
            },
            {
                "provider": "gemini",
                "adapter": "gemini",
                "supported": True,
                "authorized_inference": False,
                "inference": "not_run",
            },
            {
                "provider": "nvidia",
                "adapter": "discovery_only",
                "supported": True,
                "authorized_inference": False,
                "inference": "not_run",
            },
        ]
        for provider in ("anthropic", "openrouter", "groq", "xai", "mistral"):
            rows.append(
                {
                    "provider": provider,
                    "adapter": "none",
                    "supported": False,
                    "authorized_inference": False,
                    "inference": "not_implemented",
                }
            )
        return rows

    def set_provider_enabled(self, provider_id: str, enabled: bool) -> dict[str, Any]:
        known = {row["provider"] for row in self.adapter_contracts()}
        if provider_id not in known:
            raise KeyError("provider_not_found")
        if provider_id == "deterministic_local" and not enabled:
            raise ValueError("local_fallback_cannot_be_disabled")
        if enabled:
            self._disabled_providers.discard(provider_id)
        else:
            self._disabled_providers.add(provider_id)
        return {"provider": provider_id, "enabled": provider_id not in self._disabled_providers}

    def set_category_enabled(self, category: str, enabled: bool) -> dict[str, Any]:
        known = {spec.cost_tier for spec in self.catalog.values()}
        if category not in known:
            raise KeyError("category_not_found")
        if enabled:
            self._disabled_categories.discard(category)
        else:
            self._disabled_categories.add(category)
        return {
            "category": category,
            "enabled": category not in self._disabled_categories,
            "local_fallback_kept": True,
        }

    def route_task(
        self,
        *,
        text: str,
        require_vision: bool = False,
        require_tools: bool = False,
        critical: bool = False,
        feature: str | None = None,
    ) -> dict[str, Any]:
        """Pick a compatible model and tool chain for one request."""
        lowered = (text or "").strip().lower()
        if not any(self._model_ready(spec) for spec in self.catalog.values()):
            blocker = {
                "text": text,
                "model": None,
                "model_id": None,
                "error": "all_candidates_unavailable",
                "message": "Every permitted model is unavailable. The task can resume after a model is ready.",
                "resumable": True,
                "fabricated": False,
                "tool_chain": [],
                "workflow": "blocked",
                "step_count": 0,
            }
            self.last_route_blocker = blocker
            return blocker
        if feature and feature not in {"text", "calculator"}:
            return {
                "text": text,
                "model": None,
                "error": "unsupported_feature",
                "feature": feature,
                "message": f"Feature '{feature}' is not supported by the selected runtime.",
                "fabricated": False,
            }
        if require_vision:
            active = self.catalog.get(self.active_model)
            verified_vision = any(
                self._model_ready(spec)
                and spec.supports_vision
                and spec.capability_verification in {"verified", "local_rules"}
                for spec in self.catalog.values()
            )
            if (
                verified_vision
                and active is not None
                and self._model_ready(active)
                and not active.supports_vision
            ):
                selection = {
                    "selected": None,
                    "error": "owner_model_lacks_modality",
                    "message": "The selected model does not accept image input. No vision call was made.",
                    "active_model": self.active_model,
                }
                return {
                    "text": text,
                    "model": selection,
                    "model_id": None,
                    "tool_chain": [],
                    "workflow": "vision",
                    "step_count": 0,
                    "unsupported_call": False,
                }
            selection = self.select_model_for_task(require_vision=True)
            if selection.get("capability_verification") not in {"verified", "local_rules"}:
                selection = {
                    "selected": None,
                    "error": "no_vision_model_configured",
                    "message": "No verified vision-capable model is enabled and configured.",
                }
            return {
                "text": text,
                "model": selection,
                "tool_chain": [],
                "workflow": "vision",
                "step_count": 0,
                "unsupported_call": False,
            }
        if require_tools:
            selection = self.select_model_for_task(require_tools=True)
            return {
                "text": text,
                "model": selection,
                "model_id": selection.get("model_id"),
                "tool_chain": ["calculator"] if not selection.get("error") else [],
                "workflow": "tools",
                "step_count": 0 if selection.get("error") else 1,
            }
        if critical or self._needs_critical_model(lowered):
            selection = self.select_model_for_task(critical=True)
            return {
                "text": text,
                "model": selection,
                "model_id": selection.get("model_id"),
                "tool_chain": [],
                "workflow": "critical",
                "step_count": 0 if selection.get("error") else 1,
                "fallback_used": False,
            }
        selection = self._select_with_context(text)
        if selection.get("error"):
            return {
                "text": text,
                "model": selection,
                "model_id": None,
                "tool_chain": [],
                "workflow": "context",
                "step_count": 0,
                "truncated": False,
            }
        budgeted = self._refuse_over_budget(selection, text)
        if budgeted.get("error"):
            return {
                "text": text,
                "model": budgeted,
                "model_id": None,
                "tool_chain": [],
                "workflow": "budget",
                "step_count": 0,
                "truncated": False,
            }
        selection = budgeted
        if lowered.startswith("calculate "):
            return {
                "text": text,
                "model": selection,
                "model_id": selection["model_id"],
                "tool_chain": ["calculator"],
                "workflow": "smallest",
                "step_count": 1,
                "truncated": False,
            }
        if "research" in lowered:
            return {
                "text": text,
                "model": selection,
                "model_id": selection["model_id"],
                "tool_chain": ["browser.research"],
                "workflow": "research",
                "step_count": 1,
                "truncated": False,
            }
        return {
            "text": text,
            "model": selection,
            "model_id": selection["model_id"],
            "tool_chain": [],
            "workflow": "answer",
            "step_count": 1,
            "truncated": False,
        }

    def owner_catalog(self) -> list[dict[str, Any]]:
        return [
            self._serialize_model(spec, include_admin=True)
            for spec in self.catalog.values()
        ]

    def refresh_catalog(self) -> dict[str, Any]:
        """Report catalog refresh state. This path does not call a live provider."""
        return {
            "status": "offline",
            "reason": "catalog_refresh_unavailable",
            "refreshed_at": datetime.now(UTC).isoformat(),
            "source": "static_catalog",
            "guessed": False,
            "model_count": len(self.catalog),
        }

    def apply_discovery_snapshot(
        self,
        *,
        endpoint: str,
        max_models: int,
        discovered: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Apply an owner-approved discovery snapshot from the documented models endpoint."""
        documented = "https://integrate.api.nvidia.com/v1/models"
        if endpoint != documented:
            raise ValueError("undocumented_endpoint")
        if max_models < 1 or max_models > 32 or len(discovered) > max_models:
            raise ValueError("discovery_limit_exceeded")
        supported = {"text", "vision", "tools", "planning"}
        accepted: dict[str, dict[str, Any]] = {}
        excluded: list[str] = []
        for item in discovered:
            model_id = str(item.get("model_id") or "")
            modalities = [str(value) for value in item.get("modalities") or []]
            if not model_id or len(model_id) > 200:
                raise ValueError("invalid_discovered_model")
            if not modalities or any(modality not in supported for modality in modalities):
                excluded.append(model_id)
                continue
            accepted[model_id] = {
                "model_id": model_id,
                "provider": "nvidia",
                "modalities": modalities,
                "capability_verification": "unverified",
                "enabled": False,
                "available": False,
                "invalidated": False,
                "endpoint": documented,
            }
        previous = set(self._discovered)
        invalidated = sorted(previous - set(accepted))
        for model_id in invalidated:
            stale = dict(self._discovered[model_id])
            stale["invalidated"] = True
            stale["available"] = False
            stale["enabled"] = False
            self._discovered[model_id] = stale
        self._discovered.update(accepted)
        snapshot = [
            dict(row)
            for row in sorted(self._discovered.values(), key=lambda row: row["model_id"])
        ]
        return {
            "status": "snapshot",
            "source": "owner_approved_snapshot",
            "endpoint": documented,
            "guessed": False,
            "live_called": False,
            "max_models": max_models,
            "accepted": sorted(accepted),
            "excluded_unsupported": excluded,
            "invalidated": invalidated,
            "snapshot": snapshot,
        }

    def set_model_enabled(self, model_id: str, enabled: bool) -> dict[str, Any]:
        spec = self.catalog.get(model_id)
        if not spec:
            raise KeyError("model_not_found")
        if model_id == "vayu-local-rules-v1" and not enabled:
            raise ValueError("local_fallback_cannot_be_disabled")
        spec.enabled = bool(enabled)
        return self._serialize_model(spec, include_admin=True)

    def quota_hold(self) -> tuple[bool, int, str | None]:
        """Return whether a configured cloud model is inside a quota cooldown."""
        longest = 0
        held: str | None = None
        for spec in self.catalog.values():
            if spec.provider == "deterministic_local" or not self._model_ready(spec):
                continue
            project_id, quota_identity = self._quota_scope(spec.provider)
            cooling, remaining = self.is_in_cooldown(
                spec.provider,
                spec.model_id,
                project_id=project_id,
                quota_identity=quota_identity,
            )
            bucket = self._buckets.get(self._bucket_key(spec.provider, spec.model_id, project_id))
            quota = bucket is not None and bucket.last_error_kind == ProviderErrorKind.QUOTA_EXHAUSTED
            if cooling and quota and remaining >= longest:
                longest = remaining
                held = spec.model_id
        if held is None:
            return False, 0, None
        return True, longest, held

    def retry_text_with_local_fallback(
        self,
        *,
        preferred_model: str,
        simulated_status: int,
        expression: str,
        require_vision: bool = False,
    ) -> dict[str, Any]:
        """Retry one failed cloud text task on the local engine. No network call is made."""
        from vayu_engine.tools.calculator import CalculatorError, safe_calculate

        spec = self.catalog.get(preferred_model)
        if spec is None or spec.provider == "deterministic_local":
            raise ValueError("preferred_model_unavailable")
        if not self.provider_configured(spec.provider):
            raise ValueError("preferred_model_unavailable")
        if require_vision:
            return {
                "ok": False,
                "fallback_used": False,
                "fallback_model": None,
                "reason": "no_vision_fallback",
                "attempts": 1,
                "paid_called": False,
                "inference": "not_run",
                "result": None,
            }
        if simulated_status not in {408, 502, 503, 504}:
            raise ValueError("retry_not_authorized")
        kind = (
            ProviderErrorKind.TIMEOUT
            if simulated_status == 408
            else ProviderErrorKind.SERVICE_UNAVAILABLE
        )
        chosen = None
        skipped: list[str] = []
        for model_id in self.fallback_order:
            candidate = self.catalog.get(model_id)
            if candidate is None or model_id == preferred_model:
                skipped.append(model_id)
                continue
            if candidate.provider == "deterministic_local":
                chosen = model_id
                break
            if not self.budget.paid_fallback_authorized or not candidate.configured:
                skipped.append(model_id)
                continue
            skipped.append(model_id)
        if chosen != "vayu-local-rules-v1":
            return {
                "ok": False,
                "fallback_used": False,
                "fallback_model": None,
                "fallback_order": list(self.fallback_order),
                "skipped": skipped,
                "reason": "fallback_not_authorized",
                "attempts": 1,
                "paid_called": False,
                "inference": "not_run",
                "result": None,
            }
        try:
            calculated = safe_calculate(expression)
        except CalculatorError as exc:
            raise ValueError("local_fallback_unsupported") from exc
        return {
            "ok": True,
            "fallback_used": True,
            "fallback_model": chosen,
            "fallback_order": list(self.fallback_order),
            "skipped": skipped,
            "original_model": preferred_model,
            "original_error": kind.value,
            "attempts": 2,
            "paid_called": False,
            "inference": "local_rules",
            "result": calculated["result"],
            "expression": calculated["expression"],
        }

    def simulate_network_fault(
        self,
        *,
        fault: str,
        expression: str,
        max_attempts: int = 2,
    ) -> dict[str, Any]:
        """Classify a disposable network fault. No DNS, TLS, or provider call is made."""
        from vayu_engine.tools.calculator import CalculatorError, safe_calculate

        messages = {
            "dns": "Provider name lookup failed. No request was sent.",
            "tls": "Provider TLS handshake failed. No request was sent.",
            "disconnect": "Provider connection closed. The task was kept for recovery.",
            "slow": "Provider response exceeded the wait budget. The task was kept for recovery.",
        }
        if fault not in messages:
            raise ValueError("unknown_network_fault")
        attempts = min(max(max_attempts, 1), 2)
        try:
            calculated = safe_calculate(expression)
        except CalculatorError as exc:
            raise ValueError("local_fallback_unsupported") from exc
        return {
            "ok": True,
            "fault": fault,
            "message": messages[fault],
            "attempts": attempts,
            "attempt_cap": 2,
            "paid_called": False,
            "network_called": False,
            "fallback_used": True,
            "fallback_model": "vayu-local-rules-v1",
            "inference": "local_rules",
            "result": calculated["result"],
        }

    def set_fallback_order(self, model_ids: list[str]) -> dict[str, Any]:
        if not model_ids or len(model_ids) > 8:
            raise ValueError("invalid_fallback_order")
        cleaned: list[str] = []
        for model_id in model_ids:
            if model_id not in self.catalog:
                raise ValueError("unknown_fallback_model")
            if model_id not in cleaned:
                cleaned.append(model_id)
        self.fallback_order = cleaned
        return {"fallback_order": list(self.fallback_order)}

    def select_model_for_task(
        self,
        *,
        require_vision: bool = False,
        require_tools: bool = False,
        critical: bool = False,
        preferred_model: str | None = None,
    ) -> dict[str, Any]:
        """Select a capability-compatible, enabled, configured model without silent downgrade."""
        if preferred_model:
            spec = self.catalog.get(preferred_model)
            if not spec or not self._model_ready(spec):
                raise ValueError("preferred_model_unavailable")
            if require_vision and not spec.supports_vision:
                raise ValueError("vision_not_supported_by_model")
            return self._serialize_model(spec, include_admin=False)

        candidates = []
        for spec in self.catalog.values():
            if not self._model_ready(spec):
                continue
            if require_vision and not spec.supports_vision:
                continue
            if require_tools and (not spec.supports_tools or spec.schema_support == "unverified"):
                continue
            if critical and (
                spec.provider == "deterministic_local" or spec.cost_tier in {"low", "free"}
            ):
                continue
            candidates.append(spec)
        if not candidates:
            if require_vision:
                return {
                    "selected": None,
                    "error": "no_vision_model_configured",
                    "message": "No vision-capable model is enabled and configured.",
                }
            if require_tools:
                return {
                    "selected": None,
                    "error": "no_schema_tested_model",
                    "message": "No model with tested structured tool schema support is ready.",
                }
            if critical:
                return {
                    "selected": None,
                    "error": "no_critical_model",
                    "message": "Critical reasoning was not silently routed to a cheap unverified model.",
                }
            raise ValueError("no_models_available")
        preferred = self.catalog.get(self.active_model)
        if preferred is not None and preferred in candidates:
            return self._serialize_model(preferred, include_admin=False)
        return self._serialize_model(candidates[0], include_admin=False)

    def _needs_critical_model(self, lowered: str) -> bool:
        """Code review and proof tasks must not silently use the local rules engine."""
        markers = (
            "prove the",
            "prove that",
            "theorem",
            "review the code",
            "review this code",
            "review this python",
            "code review",
        )
        return any(marker in lowered for marker in markers)

    def _estimate_tokens(self, text: str) -> int:
        return max(1, (len(text) + 3) // 4)

    def _estimated_cost(self, spec: ModelSpec, text: str) -> float:
        tokens = self._estimate_tokens(text)
        return round(spec.est_cost_per_1k_tokens_usd * tokens / 1000, 6)

    def _refuse_over_budget(self, selection: dict[str, Any], text: str) -> dict[str, Any]:
        model_id = selection.get("model_id")
        spec = self.catalog.get(model_id) if model_id else None
        if spec is None:
            return selection
        cost = self._estimated_cost(spec, text)
        selection["estimated_cost_usd"] = cost
        allowed, reason = self.check_task_budget(cost)
        if allowed:
            selection["budget_decision"] = reason
            return selection
        if self.active_model == spec.model_id and spec.est_cost_per_1k_tokens_usd > 0:
            return {
                "selected": None,
                "error": "budget_limit_exceeded",
                "message": reason,
                "estimated_cost_usd": cost,
                "active_model": spec.model_id,
            }
        for candidate in self.catalog.values():
            if not self._model_ready(candidate) or candidate.est_cost_per_1k_tokens_usd > 0:
                continue
            if candidate.max_context_tokens < self._estimate_tokens(text):
                continue
            chosen = self._serialize_model(candidate, include_admin=False)
            chosen["estimated_tokens"] = self._estimate_tokens(text)
            chosen["context_limit"] = candidate.max_context_tokens
            chosen["estimated_cost_usd"] = 0.0
            chosen["budget_decision"] = "within_budget"
            chosen["reason"] = "paid_model_exceeded_budget"
            return chosen
        return {
            "selected": None,
            "error": "budget_limit_exceeded",
            "message": reason,
            "estimated_cost_usd": cost,
        }

    def _select_with_context(self, text: str) -> dict[str, Any]:
        estimated = self._estimate_tokens(text)
        selection = self.select_model_for_task()
        limit = int(selection.get("max_context_tokens") or 0)
        if limit and estimated <= limit:
            selection["estimated_tokens"] = estimated
            selection["context_limit"] = limit
            return selection
        wider = []
        for spec in self.catalog.values():
            if self._model_ready(spec) and spec.max_context_tokens >= estimated:
                wider.append(spec)
        if wider:
            chosen = self._serialize_model(wider[0], include_admin=False)
            chosen["estimated_tokens"] = estimated
            chosen["context_limit"] = wider[0].max_context_tokens
            chosen["reason"] = "selected_model_with_larger_context"
            return chosen
        return {
            "selected": None,
            "error": "context_limit_exceeded",
            "estimated_tokens": estimated,
            "context_limit": limit,
            "chunks_required": (estimated + max(limit, 1) - 1) // max(limit, 1),
            "message": "Input exceeds the ready model context. The text was not truncated.",
        }

    def _stage_key(self, account_id: str, task_id: str) -> str:
        return f"{account_id}:{task_id}"

    def begin_response_stage(self, task_id: str, partial: str, *, account_id: str) -> dict[str, Any]:
        record = {
            "task_id": task_id,
            "stage": "receiving",
            "partial": partial,
            "applied": 0,
            "closed": False,
        }
        self._response_stages[self._stage_key(account_id, task_id)] = record
        return dict(record)

    def close_response_stage(self, task_id: str, *, account_id: str) -> dict[str, Any]:
        record = self._response_stages.get(self._stage_key(account_id, task_id))
        if record is None:
            raise KeyError("stage_not_found")
        record["stage"] = "interrupted"
        record["closed"] = True
        return dict(record)

    def recover_response_stage(self, task_id: str, *, account_id: str) -> dict[str, Any]:
        record = self._response_stages.get(self._stage_key(account_id, task_id))
        if record is None:
            raise KeyError("stage_not_found")
        if record["applied"] == 0:
            record["applied"] = 1
            record["stage"] = "recovered"
        return {
            "task_id": task_id,
            "stage": record["stage"],
            "partial": record["partial"],
            "applied": record["applied"],
            "duplicate_side_effect": False,
            "closed": record["closed"],
        }

    def probe_models(self, model_ids: list[str], *, max_probes: int) -> dict[str, Any]:
        requested = list(dict.fromkeys(model_ids))
        if not requested:
            raise ValueError("model_ids_required")
        if len(requested) > max_probes:
            raise ValueError("probe_budget_exceeded")
        results = []
        for model_id in requested:
            spec = self.catalog.get(model_id)
            if spec is None:
                results.append({"model_id": model_id, "status": "unknown_model", "inference": "not_run"})
                continue
            results.append(
                {
                    "model_id": model_id,
                    "provider": spec.provider,
                    "status": "offline_probe",
                    "inference": "not_run",
                    "capability_verification": spec.capability_verification,
                }
            )
        return {"probed": results, "probe_count": len(results), "paid_called": False}

    def set_active_model(self, model_id: str) -> dict[str, Any]:
        spec = self.catalog.get(model_id)
        if spec is None:
            raise KeyError("model_not_found")
        previous = self.active_model
        self.active_model = model_id
        self.active_provider = spec.provider
        event = {
            "event": "model_changed",
            "previous_model": previous,
            "active_model": model_id,
            "secrets_exposed": False,
        }
        self._model_events.append(event)
        return event

    def set_privacy(self, provider: str, retention: str) -> dict[str, Any]:
        if retention not in {"provider_default", "no_training", "unavailable"}:
            raise ValueError("invalid_retention_setting")
        self._privacy[provider] = retention
        return {"provider": provider, "retention": retention, "honored": retention != "unavailable"}

    def privacy_for(self, provider: str) -> dict[str, Any]:
        retention = self._privacy.get(provider, "unavailable")
        return {"provider": provider, "retention": retention, "honored": retention != "unavailable"}

    def model_events(self) -> list[dict[str, Any]]:
        return list(self._model_events)

    def check_task_budget(self, estimated_cost_usd: float) -> tuple[bool, str]:
        if estimated_cost_usd > self.budget.per_task_limit_usd:
            return False, f"Estimated task cost (${estimated_cost_usd:.4f}) exceeds per-task cap (${self.budget.per_task_limit_usd:.2f})."
        projected = self._estimated_spend_usd + self._reserved_usd + estimated_cost_usd
        if self.budget.hard_stop and projected > self.budget.monthly_limit_usd:
            return False, f"Monthly spend hard-stop reached (${self.budget.monthly_limit_usd:.2f})."
        daily_projected = self._daily_spend_usd + self._reserved_usd + estimated_cost_usd
        if self.budget.hard_stop and daily_projected > self.budget.daily_limit_usd:
            return False, f"Daily spend hard-stop reached (${self.budget.daily_limit_usd:.2f})."
        return True, "within_budget"

    def authorize_spend(self, estimated_cost_usd: float) -> tuple[bool, str]:
        """Server-side spend gate. A model plan cannot change these limits."""
        return self.check_task_budget(estimated_cost_usd)

    def record_usage_estimate(
        self, *, model_id: str, tokens: int, cost_usd: float = 0.0
    ) -> None:
        self._estimated_tokens += max(0, tokens)
        self._estimated_spend_usd += max(0.0, cost_usd)
        self._save_spend()
        self._usage_events.append(
            {
                "model_id": model_id,
                "tokens": max(0, tokens),
                "estimated_cost_usd": round(max(0.0, cost_usd), 6),
                "timestamp": time.time(),
            }
        )

    def update_budget(
        self,
        *,
        monthly_limit_usd: float | None = None,
        per_task_limit_usd: float | None = None,
        alert_threshold_pct: int | None = None,
        hard_stop: bool | None = None,
        preview_threshold_usd: float | None = None,
        daily_limit_usd: float | None = None,
        paid_fallback_authorized: bool | None = None,
    ) -> dict[str, Any]:
        if monthly_limit_usd is not None:
            if monthly_limit_usd < 0 or monthly_limit_usd > 100000:
                raise ValueError("invalid_monthly_limit")
            self.budget.monthly_limit_usd = round(monthly_limit_usd, 2)
        if per_task_limit_usd is not None:
            if per_task_limit_usd < 0 or per_task_limit_usd > 1000:
                raise ValueError("invalid_per_task_limit")
            self.budget.per_task_limit_usd = round(per_task_limit_usd, 4)
        if alert_threshold_pct is not None:
            if alert_threshold_pct < 1 or alert_threshold_pct > 100:
                raise ValueError("invalid_alert_threshold")
            self.budget.alert_threshold_pct = int(alert_threshold_pct)
        if hard_stop is not None:
            self.budget.hard_stop = bool(hard_stop)
        if preview_threshold_usd is not None:
            if preview_threshold_usd < 0 or preview_threshold_usd > 1000:
                raise ValueError("invalid_preview_threshold")
            self.budget.preview_threshold_usd = round(preview_threshold_usd, 4)
        if daily_limit_usd is not None:
            if daily_limit_usd < 0 or daily_limit_usd > 100000:
                raise ValueError("invalid_daily_limit")
            self.budget.daily_limit_usd = round(daily_limit_usd, 4)
        if paid_fallback_authorized is not None:
            self.budget.paid_fallback_authorized = bool(paid_fallback_authorized)
        self._save_spend()
        return self.usage_summary()

    def preview_spend(self, *, model_id: str, tokens: int) -> dict[str, Any]:
        spec = self.catalog.get(model_id)
        if spec is None:
            raise KeyError("model_not_found")
        if tokens < 1 or tokens > 100000:
            raise ValueError("invalid_token_estimate")
        pricing_known = spec.provider == "deterministic_local" or spec.est_cost_per_1k_tokens_usd > 0
        estimate = (
            round((tokens / 1000.0) * float(spec.est_cost_per_1k_tokens_usd), 6) if pricing_known else None
        )
        allowed, reason = self.check_task_budget(estimate or 0.0)
        preview_id = f"prv_{uuid.uuid4().hex[:12]}"
        record = {
            "preview_id": preview_id,
            "model_id": model_id,
            "tokens": tokens,
            "estimated_cost_usd": estimate,
            "cost_known": pricing_known,
            "pricing_source": "documented_catalog" if pricing_known else "unknown",
            "estimated_at": datetime.now(UTC).isoformat(),
            "is_estimate": True,
            "above_threshold": bool(estimate is not None and estimate >= self.budget.preview_threshold_usd),
            "cancellable": True,
            "started": False,
            "cancelled": False,
            "within_budget": allowed,
            "budget_reason": reason,
            "paid_called": False,
        }
        self._spend_previews[preview_id] = record
        return dict(record)

    def cancel_spend_preview(self, preview_id: str) -> dict[str, Any]:
        record = self._spend_previews.get(preview_id)
        if record is None:
            raise KeyError("preview_not_found")
        if record["started"]:
            raise ValueError("preview_already_started")
        record["cancelled"] = True
        record["started"] = False
        return dict(record)

    def reserve_spend(self, *, model_id: str, tokens: int) -> dict[str, Any]:
        with self._budget_lock:
            preview = self.preview_spend(model_id=model_id, tokens=tokens)
            if not preview["within_budget"] or not preview["cost_known"]:
                preview["reserved"] = False
                preview["started"] = False
                return preview
            reservation_id = f"rsv_{uuid.uuid4().hex[:12]}"
            amount = float(preview["estimated_cost_usd"] or 0.0)
            self._reserved_usd += amount
            record = {
                "reservation_id": reservation_id,
                "model_id": model_id,
                "tokens": tokens,
                "reserved_usd": amount,
                "started": False,
                "paid_called": False,
                "status": "reserved",
            }
            self._reservations[reservation_id] = record
            self._save_spend()
            return dict(record)

    def cancel_reservation(self, reservation_id: str) -> dict[str, Any]:
        with self._budget_lock:
            record = self._reservations.get(reservation_id)
            if record is None:
                raise KeyError("reservation_not_found")
            if record["status"] == "completed":
                raise ValueError("reservation_already_completed")
            if record["status"] == "cancelled":
                replay = dict(record)
                replay["duplicate_release"] = False
                return replay
            self._reserved_usd = max(0.0, self._reserved_usd - float(record["reserved_usd"]))
            record["status"] = "cancelled"
            record["released_usd"] = record["reserved_usd"]
            record["paid_called"] = False
            self._save_spend()
            return dict(record)

    def complete_reservation(
        self,
        reservation_id: str,
        *,
        actual_tokens: int | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        cache_tokens: int | None = None,
        tool_tokens: int | None = None,
    ) -> dict[str, Any]:
        with self._budget_lock:
            return self._complete_reservation_locked(
                reservation_id,
                actual_tokens=actual_tokens,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cache_tokens=cache_tokens,
                tool_tokens=tool_tokens,
            )

    def _complete_reservation_locked(
        self,
        reservation_id: str,
        *,
        actual_tokens: int | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        cache_tokens: int | None = None,
        tool_tokens: int | None = None,
    ) -> dict[str, Any]:
        record = self._reservations.get(reservation_id)
        if record is None:
            raise KeyError("reservation_not_found")
        if record["status"] == "completed":
            replay = dict(record)
            replay["duplicate_settlement"] = False
            return replay
        if record["status"] == "cancelled":
            raise ValueError("reservation_cancelled")
        self._reserved_usd = max(0.0, self._reserved_usd - float(record["reserved_usd"]))
        actual = record["reserved_usd"]
        if actual_tokens is not None:
            spec = self.catalog[record["model_id"]]
            actual = round((actual_tokens / 1000.0) * float(spec.est_cost_per_1k_tokens_usd), 6)
        self._estimated_spend_usd += actual
        self._daily_spend_usd += actual
        for key, value in {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cache_tokens": cache_tokens,
            "tool_tokens": tool_tokens,
        }.items():
            if value is not None:
                current = self._usage_breakdown[key]
                self._usage_breakdown[key] = (current or 0) + value
        record["status"] = "completed"
        record["actual_cost_usd"] = actual
        record["reconciled"] = actual_tokens is not None
        record["paid_called"] = False
        self._save_spend()
        return dict(record)

    def dispatch_paid(self, model_id: str) -> dict[str, Any]:
        spec = self.catalog.get(model_id)
        if spec is None:
            raise KeyError("model_not_found")
        approved = self.budget.paid_fallback_authorized or self.active_model == model_id
        if spec.provider != "deterministic_local" and not approved:
            return {
                "model_id": model_id,
                "denied": True,
                "reason": "paid_not_approved",
                "paid_called": False,
                "started": False,
            }
        return {
            "model_id": model_id,
            "denied": False,
            "paid_called": False,
            "started": False,
            "reason": "offline_dispatch_not_executed",
        }

    def paid_fallback_allowed(self) -> dict[str, Any]:
        return {
            "authorized": self.budget.paid_fallback_authorized,
            "auto_enabled": False,
            "paid_called": False,
        }

    def shared_quota_units(self, provider: str, project_group: str, key_count: int) -> dict[str, Any]:
        return {
            "provider": provider,
            "project_group": project_group,
            "key_count": key_count,
            "quota_units": 1,
            "multiplied_by_keys": False,
        }

    def usage_summary(self) -> dict[str, Any]:
        limit = self.budget.monthly_limit_usd
        pct = round((self._estimated_spend_usd / limit) * 100, 2) if limit > 0 else 0.0
        models = []
        for key, bucket in self._buckets.items():
            _project, provider, model = key.split(":", 2)
            ordered = sorted(bucket.latencies_ms)
            models.append(
                {
                    "provider": provider,
                    "model_id": model,
                    "calls": bucket.call_count,
                    "samples": len(ordered),
                    "p50_ms": ordered[len(ordered) // 2] if ordered else None,
                }
            )
        return {
            "is_estimate": True,
            "reconciled_with_billing": False,
            "estimated_spend_usd": round(self._estimated_spend_usd, 6),
            "estimated_tokens": self._estimated_tokens,
            "event_count": len(self._usage_events),
            "request_count": sum(bucket.call_count for bucket in self._buckets.values()),
            "models": models,
            "budget": {
                "monthly_limit_usd": self.budget.monthly_limit_usd,
                "per_task_limit_usd": self.budget.per_task_limit_usd,
                "alert_threshold_pct": self.budget.alert_threshold_pct,
                "hard_stop": self.budget.hard_stop,
                "preview_threshold_usd": self.budget.preview_threshold_usd,
                "daily_limit_usd": self.budget.daily_limit_usd,
                "paid_fallback_authorized": self.budget.paid_fallback_authorized,
            },
            "daily_spend_usd": round(self._daily_spend_usd, 6),
            "reserved_usd": round(self._reserved_usd, 6),
            "usage_breakdown": dict(self._usage_breakdown),
            "utilization_pct": pct,
            "alert_triggered": pct >= self.budget.alert_threshold_pct,
            "error_counts": dict(self.error_counts),
        }


def normalize_openai_message(payload: dict[str, Any]) -> dict[str, Any]:
    """Read text and usage from a documented OpenAI-compatible chat response."""
    if not isinstance(payload, dict):
        raise TypeError("unsupported_openai_payload")
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise TypeError("unsupported_openai_payload")
    message = choices[0].get("message")
    if not isinstance(message, dict) or not isinstance(message.get("content"), str):
        raise TypeError("unsupported_openai_payload")
    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    return {
        "text": message["content"],
        "input_tokens": usage.get("prompt_tokens"),
        "output_tokens": usage.get("completion_tokens"),
        "provider": "openai_compatible",
        "live_call": False,
    }


def normalize_gemini_message(payload: dict[str, Any]) -> dict[str, Any]:
    """Read text and usage from a documented Gemini generateContent response."""
    if not isinstance(payload, dict):
        raise TypeError("unsupported_gemini_payload")
    candidates = payload.get("candidates")
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        raise TypeError("unsupported_gemini_payload")
    content = candidates[0].get("content")
    parts = content.get("parts") if isinstance(content, dict) else None
    if not isinstance(parts, list):
        raise TypeError("unsupported_gemini_payload")
    text = "".join(
        str(part.get("text") or "") for part in parts if isinstance(part, dict)
    )
    usage = payload.get("usageMetadata") if isinstance(payload.get("usageMetadata"), dict) else {}
    return {
        "text": text,
        "input_tokens": usage.get("promptTokenCount"),
        "output_tokens": usage.get("candidatesTokenCount"),
        "provider": "gemini",
        "live_call": False,
    }


def normalize_anthropic_message(payload: dict[str, Any]) -> dict[str, Any]:
    """Read text and usage from a documented Anthropic Messages response."""
    if not isinstance(payload, dict) or payload.get("type") != "message":
        raise ValueError("unsupported_anthropic_payload")
    parts: list[str] = []
    for block in payload.get("content") or []:
        if isinstance(block, dict) and block.get("type") == "text":
            parts.append(str(block.get("text") or ""))
    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    return {
        "text": "".join(parts),
        "input_tokens": usage.get("input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "provider": "anthropic",
        "live_call": False,
    }
