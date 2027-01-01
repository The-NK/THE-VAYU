"""Environment-driven configuration for Vayu Engine.

Safety note:
- No credentials or API keys are ever hardcoded in this module.
- All paths used by the sandbox are resolved relative to an explicit data root
  so agent file operations cannot escape into host system directories.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from cryptography.fernet import Fernet


@dataclass(frozen=True)
class VayuConfig:
    """Immutable runtime configuration loaded from environment variables."""

    env: str = "development"
    host: str = "127.0.0.1"
    port: int = 8420
    data_dir: Path = field(default_factory=lambda: Path("./.vayu_data").resolve())
    encryption_key: str | None = None
    # A trusted TinyASR library and its language packs. Unset means no local speech.
    speech_dir: Path | None = None
    allowed_hosts: tuple[str, ...] = (
        "en.wikipedia.org",
        "docs.python.org",
        "developer.android.com",
        "tauri.app",
    )
    cors_origins: tuple[str, ...] = (
        "http://localhost:1420",
        "http://127.0.0.1:1420",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "tauri://localhost",
        "http://tauri.localhost",
    )
    migrate_on_start: bool = True
    batch_confirmation_threshold: int = 5
    voice_latency_budget_ms: int = 450
    llm_provider: str = "deterministic_local"
    llm_model: str = ""
    llm_api_key: str = ""
    storage_limit_bytes: int | None = None
    max_tasks_per_account: int = 100

    @property
    def sandbox_workspace_dir(self) -> Path:
        return (self.data_dir / "sandbox_workspace").resolve()

    @property
    def sandbox_trash_dir(self) -> Path:
        return (self.data_dir / "sandbox_trash").resolve()

    @property
    def audit_log_path(self) -> Path:
        return (self.data_dir / "audit_log.jsonl").resolve()

    @property
    def memory_db_path(self) -> Path:
        return (self.data_dir / "memory_store.json").resolve()

    @classmethod
    def from_env(cls, data_dir_override: Path | None = None) -> VayuConfig:
        raw_dir = data_dir_override or Path(os.getenv("VAYU_DATA_DIR", "./.vayu_data"))
        data_dir = raw_dir.expanduser().resolve()

        raw_hosts = os.getenv(
            "VAYU_ALLOWED_HOSTS",
            "en.wikipedia.org,docs.python.org,developer.android.com,tauri.app",
        )
        allowed_hosts = tuple(
            h.strip().lower() for h in raw_hosts.split(",") if h.strip()
        )

        raw_cors = os.getenv(
            "VAYU_CORS_ORIGINS",
            "http://localhost:1420,http://127.0.0.1:1420,http://localhost:8080,http://127.0.0.1:8080,tauri://localhost,http://tauri.localhost",
        )
        cors_origins = tuple(o.strip() for o in raw_cors.split(",") if o.strip())

        raw_key = os.getenv("VAYU_ENCRYPTION_KEY", "").strip() or None
        raw_speech = os.getenv("VAYU_SPEECH_DIR", "").strip()
        env_name = os.getenv("VAYU_ENV", "development").strip() or "development"
        if env_name not in {"development", "staging", "production"}:
            raise ValueError("VAYU_ENV must be development, staging, or production")
        port = _env_int("VAYU_PORT", "8420", minimum=1, maximum=65535)
        batch = _env_int("VAYU_BATCH_CONFIRMATION_THRESHOLD", "5", minimum=1, maximum=1000)
        latency = _env_int("VAYU_VOICE_LATENCY_BUDGET_MS", "450", minimum=1, maximum=60000)
        if raw_key is not None:
            try:
                Fernet(raw_key.encode("ascii"))
            except (ValueError, TypeError) as exc:
                raise ValueError(
                    "VAYU_ENCRYPTION_KEY must be a Fernet key; the value was not repeated"
                ) from exc

        return cls(
            env=env_name,
            host=os.getenv("VAYU_HOST", "127.0.0.1"),
            port=port,
            data_dir=data_dir,
            encryption_key=raw_key,
            speech_dir=Path(raw_speech).expanduser().resolve() if raw_speech else None,
            allowed_hosts=allowed_hosts,
            cors_origins=cors_origins,
            batch_confirmation_threshold=batch,
            voice_latency_budget_ms=latency,
            llm_provider=os.getenv("VAYU_LLM_PROVIDER", "deterministic_local"),
            llm_model=os.getenv("VAYU_LLM_MODEL", ""),
            llm_api_key=os.getenv("VAYU_LLM_API_KEY", ""),
            max_tasks_per_account=_env_int(
                "VAYU_MAX_TASKS_PER_ACCOUNT", "100", minimum=1, maximum=1000
            ),
        )


def _env_int(name: str, default: str, *, minimum: int, maximum: int) -> int:
    raw = os.getenv(name, default).strip() or default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer from {minimum} to {maximum}") from exc
    if value < minimum or value > maximum:
        raise ValueError(f"{name} must be an integer from {minimum} to {maximum}")
    return value
