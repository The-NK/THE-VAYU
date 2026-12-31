"""Versioned skill manifests, strict validation, and per-task execution budgeting.

Security invariants:
- Rejects unsupported schema versions, unrecognized scopes, or arbitrary shell execution.
- Distinguishes read, draft, write, and destructive side-effect classes explicitly.
- Keeps capabilities discoverable through a typed registry rather than guessed API names.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

SUPPORTED_MANIFEST_VERSIONS = frozenset({"1.0"})
ALLOWED_SCOPES = frozenset(
    {
        "assistant:read",
        "research:read",
        "files.sandbox:read",
        "files.sandbox:write",
        "files.sandbox:delete",
        "calendar.events:read",
        "calendar.events:write",
        "notes:read",
        "notes:write",
        "data:analyze",
        "artifacts:export",
        "code:inspect",
        "voice.microphone",
    }
)
ALLOWED_SIDE_EFFECTS = frozenset({"read", "draft", "write", "destructive"})
_SKILL_ID_RE = re.compile(r"^[a-z][a-z0-9_.-]{2,48}$")


class SkillValidationError(ValueError):
    """Raised when a skill manifest violates schema, scope, or safety policy."""


@dataclass(frozen=True)
class SkillManifest:
    skill_id: str
    version: str
    label: str
    purpose: str
    platforms: tuple[str, ...]
    required_scopes: tuple[str, ...]
    side_effect_class: str
    requires_verification: bool = False
    available: bool = True
    unavailable_reason: str | None = None
    arbitrary_exec: bool = False
    parameters: tuple[str, ...] = ()
    confirmation_rule: str = "none"
    verification_method: str = "policy_result"
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "version": self.version,
            "label": self.label,
            "purpose": self.purpose,
            "platforms": list(self.platforms),
            "required_scopes": list(self.required_scopes),
            "side_effect_class": self.side_effect_class,
            "requires_verification": self.requires_verification,
            "parameters": list(self.parameters),
            "confirmation_rule": self.confirmation_rule,
            "verification_method": self.verification_method,
            "available": self.available,
            "unavailable_reason": self.unavailable_reason,
        }


def validate_manifest(raw: dict[str, Any]) -> SkillManifest:
    if not isinstance(raw, dict):
        raise SkillValidationError("manifest_must_be_object")
    if raw.get("arbitrary_exec") is True or raw.get("shell") is True:
        raise SkillValidationError("arbitrary_code_execution_forbidden")
    sid = str(raw.get("skill_id") or "").strip()
    if not _SKILL_ID_RE.match(sid):
        raise SkillValidationError("invalid_skill_id")
    ver = str(raw.get("version") or "").strip()
    if ver not in SUPPORTED_MANIFEST_VERSIONS:
        raise SkillValidationError(f"unsupported_manifest_version:{ver}")
    side_fx = str(raw.get("side_effect_class") or "").strip().lower()
    if side_fx not in ALLOWED_SIDE_EFFECTS:
        raise SkillValidationError(f"invalid_side_effect_class:{side_fx}")
    scopes = tuple(str(s).strip() for s in (raw.get("required_scopes") or []))
    for sc in scopes:
        if sc not in ALLOWED_SCOPES:
            raise SkillValidationError(f"unrecognized_scope:{sc}")
    platforms = tuple(str(p).strip().lower() for p in (raw.get("platforms") or ["backend"]))
    if not platforms:
        raise SkillValidationError("platforms_required")
    label = str(raw.get("label") or sid).strip()[:80]
    purpose = str(raw.get("purpose") or "").strip()[:240]
    if not purpose:
        raise SkillValidationError("purpose_required")
    return SkillManifest(
        skill_id=sid,
        version=ver,
        label=label,
        purpose=purpose,
        platforms=platforms,
        required_scopes=scopes,
        side_effect_class=side_fx,
        requires_verification=bool(raw.get("requires_verification", side_fx in {"write", "destructive"})),
        available=bool(raw.get("available", True)),
        unavailable_reason=(str(raw["unavailable_reason"])[:200] if raw.get("unavailable_reason") else None),
        parameters=tuple(str(p).strip()[:40] for p in (raw.get("parameters") or []) if str(p).strip()),
        confirmation_rule=str(raw.get("confirmation_rule") or "none").strip()[:80] or "none",
        verification_method=str(raw.get("verification_method") or "policy_result").strip()[:80]
        or "policy_result",
    )


def default_skills() -> list[SkillManifest]:
    return [
        SkillManifest(
            skill_id="research.wikipedia",
            version="1.0",
            label="Wikipedia Encyclopedia Search",
            purpose="Live encyclopedia lookup via MediaWiki API (NOT general web search).",
            platforms=("backend", "browser", "desktop", "android"),
            required_scopes=("research:read",),
            side_effect_class="read",
            parameters=("query",),
            confirmation_rule="none",
            verification_method="opened_citation",
        ),
        SkillManifest(
            skill_id="research.public_url",
            version="1.0",
            label="Public HTTPS Source Retriever",
            purpose="SSRF- and size-bounded reader for public HTTPS HTML, text, JSON, and simple PDFs.",
            platforms=("backend", "browser", "desktop"),
            required_scopes=("research:read",),
            side_effect_class="read",
            parameters=("url",),
            confirmation_rule="none",
            verification_method="fetch_status",
        ),
        SkillManifest(
            skill_id="research.general_web",
            version="1.0",
            label="General Web Search (Tavily/Brave)",
            purpose="Authorized multi-domain web search requiring an owner-vault Tavily or Brave API key.",
            platforms=("backend", "browser", "desktop"),
            required_scopes=("research:read",),
            side_effect_class="read",
            parameters=("query",),
            confirmation_rule="owner_key_required",
            verification_method="opened_citation",
            available=False,
            unavailable_reason="Owner must add TAVILY_API_KEY or BRAVE_API_KEY in Settings -> Owner AI Vault.",
        ),
        SkillManifest(
            skill_id="math.calculator",
            version="1.0",
            label="Exact Decimal Calculator",
            purpose="Safe AST-based Decimal arithmetic without eval/exec.",
            platforms=("backend", "browser", "desktop", "android"),
            required_scopes=("assistant:read",),
            side_effect_class="read",
            parameters=("expression",),
            confirmation_rule="none",
            verification_method="exact_decimal",
        ),
        SkillManifest(
            skill_id="data.csv_analysis",
            version="1.0",
            label="CSV Analysis & SVG Charts",
            purpose="Schema validation, missing-value reporting, exact Decimal aggregation, and SVG bar charts.",
            platforms=("backend", "browser", "desktop"),
            required_scopes=("data:analyze",),
            side_effect_class="read",
            parameters=("content", "group_by", "value_col"),
            confirmation_rule="none",
            verification_method="schema_check",
        ),
        SkillManifest(
            skill_id="artifacts.export",
            version="1.0",
            label="Verified Artifact Exporter",
            purpose="Exports real PDF, XLSX (with formulas), HTML slides, MD, TXT, JSON, and CSV inside sandbox.",
            platforms=("backend", "browser", "desktop"),
            required_scopes=("artifacts:export", "files.sandbox:write"),
            side_effect_class="write",
            requires_verification=True,
            parameters=("format", "relative_path", "content"),
            confirmation_rule="files.sandbox",
            verification_method="independent_parser",
        ),
        SkillManifest(
            skill_id="notes.personal",
            version="1.0",
            label="Account-Scoped Personal Notes",
            purpose="Create, list, edit, search, and delete private notes isolated per account.",
            platforms=("backend", "browser", "desktop", "android"),
            required_scopes=("notes:read", "notes:write"),
            side_effect_class="write",
            requires_verification=True,
            parameters=("title", "content", "expected_revision"),
            confirmation_rule="delete_requires_confirmation",
            verification_method="revision_and_account",
        ),
        SkillManifest(
            skill_id="code.scoped_inspect",
            version="1.0",
            label="Scoped Code Inspector",
            purpose="Read-only inspection and diff previews jailed to sandbox_workspace/projects/<name>.",
            platforms=("backend", "browser", "desktop"),
            required_scopes=("code:inspect",),
            side_effect_class="read",
            parameters=("project", "path"),
            confirmation_rule="none",
            verification_method="sandbox_path",
        ),
        SkillManifest(
            skill_id="files.bulk_organizer",
            version="1.0",
            label="Bulk File Rename & Move",
            purpose="Metadata-only listing, collision preview, single-use approval, two-phase transactional rename/move, and rollback inside authorized_files.",
            platforms=("backend", "desktop"),
            required_scopes=("files.sandbox:read", "files.sandbox:write"),
            side_effect_class="write",
            requires_verification=True,
            parameters=("operations", "approval_id"),
            confirmation_rule="single_use_approval",
            verification_method="rollback_record",
        ),
        SkillManifest(
            skill_id="media.video_render",
            version="1.0",
            label="Video Generation",
            purpose="Video rendering is not configured in this installation.",
            platforms=("backend",),
            required_scopes=("artifacts:export",),
            side_effect_class="write",
            parameters=("prompt",),
            confirmation_rule="unavailable",
            verification_method="provider_unavailable",
            available=False,
            unavailable_reason="No authorized video rendering provider configured.",
        ),
    ]


class SkillRegistry:
    """Validated capability catalog with per-task execution budget enforcement."""

    def __init__(self) -> None:
        self._skills: dict[str, SkillManifest] = {}
        for sk in default_skills():
            self._skills[sk.skill_id] = sk

    def register_raw(self, raw: dict[str, Any]) -> SkillManifest:
        manifest = validate_manifest(raw)
        self._skills[manifest.skill_id] = manifest
        return manifest

    def get(self, skill_id: str) -> SkillManifest | None:
        return self._skills.get(skill_id)

    def list_skills(self, *, search_configured: bool = False) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for sk in self._skills.values():
            item = sk.to_dict()
            if sk.skill_id == "research.general_web" and search_configured:
                item["available"] = True
                item["unavailable_reason"] = None
            out.append(item)
        return out

    @staticmethod
    def check_task_budget(*, requested_steps: int, max_steps: int = 8) -> tuple[bool, str]:
        if requested_steps <= 0:
            return False, "invalid_step_count"
        if requested_steps > max_steps:
            return False, f"task_budget_exceeded:{requested_steps}>{max_steps}"
        return True, "within_budget"
