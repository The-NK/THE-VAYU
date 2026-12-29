"""Capability-aware AI provider orchestration with error classification and cooldowns.

Guarantees:
- No credentials are ever logged, returned in responses, or bundled in clients.
- Defaults to `deterministic_local` (zero external network egress).
- Classifies 401/403, 429 (with Retry-After), shared project/model quota exhaustion,
  503 overload, timeouts, and malformed structured plans without retry storms.
"""

from __future__ import annotations

import json
import time
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, ValidationError


class ProviderErrorKind(str, Enum):
    NONE = "none"
    NOT_CONFIGURED = "not_configured"
    INVALID_CREDENTIALS = "invalid_credentials"
    RATE_LIMITED = "rate_limited"
    QUOTA_EXHAUSTED = "quota_exhausted"
    SERVICE_UNAVAILABLE = "service_unavailable"
    TIMEOUT = "timeout"
    MALFORMED_RESPONSE = "malformed_response"


class StructuredStepSchema(BaseModel):
    action_type: str = Field(min_length=1, max_length=64)
    summary: str = Field(min_length=1, max_length=300)
    target_app: str | None = Field(default=None, max_length=120)
    recipient: str | None = Field(default=None, max_length=120)
    target_path: str | None = Field(default=None, max_length=240)
    parameters: dict[str, Any] = Field(default_factory=dict)


class StructuredPlanSchema(BaseModel):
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


@dataclass
class BucketState:
    cooldown_until: float = 0.0
    last_error_kind: ProviderErrorKind = ProviderErrorKind.NONE
    call_count: int = 0
    error_count: int = 0
    latencies_ms: deque[float] = field(default_factory=lambda: deque(maxlen=50))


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
    }
)


class ProviderRouter:
    """Manages provider capability metadata, error classification, cooldowns, and metrics."""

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
        self._buckets: dict[str, BucketState] = {}
        self.error_counts: dict[str, int] = {}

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
    ) -> tuple[ProviderErrorKind, int | None, str]:
        prov = provider or self.active_provider
        mod = model or self.active_model
        b = self._bucket(self._bucket_key(prov, mod, project_id))
        b.error_count += 1
        now = time.monotonic()

        if status_code in (401, 403):
            kind = ProviderErrorKind.INVALID_CREDENTIALS
            msg = "Authentication failed. Verify server-side provider credentials."
            cooldown = None
        elif status_code == 429 and quota_exhausted:
            kind = ProviderErrorKind.QUOTA_EXHAUSTED
            cooldown = max(retry_after or 3600, 60)
            b.cooldown_until = now + cooldown
            msg = "Shared project/model quota exhausted. Task preserved; avoid retrying until cooldown ends."
        elif status_code == 429:
            kind = ProviderErrorKind.RATE_LIMITED
            cooldown = max(retry_after or 30, 1)
            b.cooldown_until = now + cooldown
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
        else:
            kind = ProviderErrorKind.SERVICE_UNAVAILABLE
            cooldown = None
            msg = "Provider returned an unexpected error."

        b.last_error_kind = kind
        self.error_counts[kind.value] = self.error_counts.get(kind.value, 0) + 1
        return kind, cooldown, msg

    def is_in_cooldown(
        self, provider: str | None = None, model: str | None = None, project_id: str | None = None
    ) -> tuple[bool, int]:
        key = self._bucket_key(provider or self.active_provider, model or self.active_model, project_id)
        b = self._buckets.get(key)
        if not b:
            return False, 0
        rem = b.cooldown_until - time.monotonic()
        if rem > 0:
            return True, int(rem) + 1
        return False, 0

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

        if target == "deterministic_local" and simulated_status is None:
            latency = round((time.perf_counter() - start) * 1000, 2)
            self.record_latency(target, self.active_model, latency)
            return ProviderCheckResult(
                provider=target,
                model=self.active_model,
                ok=True,
                status="ok",
                error_kind=ProviderErrorKind.NONE,
                message="Local deterministic engine is ready. Zero external API egress.",
                latency_ms=latency,
            )

        cooling, rem = self.is_in_cooldown(target, self.active_model)
        if cooling and simulated_status is None:
            return ProviderCheckResult(
                provider=target,
                model=self.active_model,
                ok=False,
                status="cooldown",
                error_kind=ProviderErrorKind.RATE_LIMITED,
                message=f"Provider is in cooldown for {rem}s to avoid retry storms.",
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
                retry_after_seconds=rem,
                attempts=0,
            )

        if simulated_status is not None and simulated_status >= 400:
            kind, cooldown, msg = self.classify_http_error(
                simulated_status,
                retry_after=retry_after,
                quota_exhausted=quota_exhausted,
                provider=target,
                model=self.active_model,
            )
            return ProviderCheckResult(
                provider=target,
                model=self.active_model,
                ok=False,
                status=kind.value,
                error_kind=kind,
                message=msg,
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
                retry_after_seconds=cooldown,
                attempts=1,
            )

        if target != "deterministic_local" and not self.api_key_configured:
            return ProviderCheckResult(
                provider=target,
                model=self.active_model,
                ok=False,
                status="not_configured",
                error_kind=ProviderErrorKind.NOT_CONFIGURED,
                message="No server-side API key configured for this provider.",
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
            )

        latency = round((time.perf_counter() - start) * 1000, 2)
        self.record_latency(target, self.active_model, latency)
        return ProviderCheckResult(
            provider=target,
            model=self.active_model,
            ok=True,
            status="ok",
            error_kind=ProviderErrorKind.NONE,
            message="Provider configuration verified (offline mode; no paid call executed).",
            latency_ms=latency,
        )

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

    def status_snapshot(self) -> dict[str, Any]:
        cooling, rem = self.is_in_cooldown()
        return {
            "active_provider": self.active_provider,
            "active_model": self.active_model,
            "credentials_configured": self.api_key_configured,
            "in_cooldown": cooling,
            "cooldown_remaining_seconds": rem,
            "latency": self.latency_summary(),
            "error_counts": dict(self.error_counts),
            "providers": [
                {
                    "id": "deterministic_local",
                    "label": "Local Deterministic Engine",
                    "model": "vayu-local-rules-v1",
                    "status": "available",
                    "egress": "local_only",
                    "configured": True,
                },
                {
                    "id": "openai_compatible",
                    "label": "OpenAI-Compatible API",
                    "model": self.active_model if self.active_provider == "openai_compatible" else "not_set",
                    "status": "configured" if (self.active_provider == "openai_compatible" and self.api_key_configured) else "not_configured",
                    "egress": "cloud",
                    "configured": self.active_provider == "openai_compatible" and self.api_key_configured,
                },
                {
                    "id": "gemini",
                    "label": "Google Gemini API",
                    "model": self.active_model if self.active_provider == "gemini" else "not_set",
                    "status": "configured" if (self.active_provider == "gemini" and self.api_key_configured) else "not_configured",
                    "egress": "cloud",
                    "configured": self.active_provider == "gemini" and self.api_key_configured,
                },
            ],
        }
