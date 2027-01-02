"""Encrypted Memory, Routines, Permissions, and Cross-Device State for Vayu.

Data safety rules:
1. Sensitive fields (contact notes, sensitive preferences, project notes)
   are encrypted at rest using Fernet symmetric encryption.
2. Passwords, PINs, OTPs, recovery phrases, and payment card numbers are
   strictly forbidden and rejected before persistence.
3. Users can inspect, export, or delete all memory at any time.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet
from pydantic import BaseModel, Field


class CredentialStorageForbiddenError(ValueError):
    """Raised when caller attempts to store credentials or payment info in memory."""


FORBIDDEN_MEMORY_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(password|passcode|pin code|cvv|seed phrase|recovery phrase|private key)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:otp|api[ _-]?key|access[ _-]?token|bearer|secret)\b|sk-[a-zA-Z0-9_-]{16,}", re.IGNORECASE
    ),
    re.compile(r"\b(?:\d[ -]*?){13,19}\b"),  # Payment card digit sequences
    re.compile(r"\b(sk_live_|pk_live_|ghp_|AIza)[A-Za-z0-9_\-]{10,}\b"),
)


def assert_no_credentials(text: str) -> None:
    """Reject credential or payment data before storing in Vayu memory."""
    for pattern in FORBIDDEN_MEMORY_PATTERNS:
        if pattern.search(text):
            raise CredentialStorageForbiddenError(
                "Vayu never stores passwords, PINs, API secrets, or payment card details."
            )


class UserPreference(BaseModel):
    pref_id: str = Field(default_factory=lambda: f"pref_{uuid.uuid4().hex[:10]}")
    account_id: str = "owner"
    key: str
    value: str
    purpose: str = "user_requested"
    is_sensitive: bool = False
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class ContactNote(BaseModel):
    contact_id: str = Field(default_factory=lambda: f"cnt_{uuid.uuid4().hex[:10]}")
    account_id: str = "owner"
    name: str
    preferred_channel: str = "whatsapp"
    handle: str = ""
    relationship_notes: str = ""
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class ProjectState(BaseModel):
    project_id: str = Field(default_factory=lambda: f"prj_{uuid.uuid4().hex[:10]}")
    account_id: str = "owner"
    name: str
    status: str = "active"
    workspace_folder: str = ""
    summary: str = ""
    previous_summary: str = ""
    summary_fallible: bool = True
    summary_corrected: bool = False
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class RoutineStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"


class Routine(BaseModel):
    routine_id: str = Field(default_factory=lambda: f"rtn_{uuid.uuid4().hex[:10]}")
    account_id: str = "owner"
    name: str
    trigger: str  # e.g. "daily 08:30", "weekdays 18:00", "on_arrive_home"
    command_template: str
    status: RoutineStatus = RoutineStatus.ACTIVE
    suggested_by_vayu: bool = False
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class PermissionGrant(BaseModel):
    permission_id: str
    title: str
    description: str
    scope: str  # e.g. "android.microphone", "calendar.read_write", "files.sandbox"
    granted: bool = False
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    expires_at: str | None = None
    device_id: str | None = None


class RoutineSuggestion(BaseModel):
    suggestion_id: str = Field(default_factory=lambda: f"sug_{uuid.uuid4().hex[:8]}")
    proposed_name: str
    proposed_trigger: str
    command_template: str
    reason: str


class MemoryStore:
    """Encrypted JSON-backed memory repository with export and full wipe support."""

    def __init__(self, db_path: Path, encryption_key: str | None = None) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._fernet = Fernet(self._resolve_key(db_path.parent, encryption_key))

        self.preferences: dict[str, UserPreference] = {}
        self.contacts: dict[str, ContactNote] = {}
        self.projects: dict[str, ProjectState] = {}
        self.routines: dict[str, Routine] = {}
        self.permissions: dict[str, PermissionGrant] = self._default_permissions()
        # Owner grants stay in `permissions`. Other accounts start denied and never inherit them.
        self.account_permissions: dict[str, dict[str, PermissionGrant]] = {}
        self.pattern_counts: dict[str, int] = {}
        self.memory_flags: dict[str, bool] = {"owner": True}

        if self.db_path.exists():
            self._load()
        else:
            self._save()

    @property
    def memory_enabled(self) -> bool:
        return self.memory_flags.get("owner", True)

    @memory_enabled.setter
    def memory_enabled(self, enabled: bool) -> None:
        self.memory_flags["owner"] = bool(enabled)

    def enabled_for(self, account_id: str) -> bool:
        return self.memory_flags.get(account_id, True)

    @staticmethod
    def _slot(account_id: str, key: str) -> str:
        return f"{account_id}\n{key}"

    @staticmethod
    def _resolve_key(data_dir: Path, provided_key: str | None) -> bytes:
        if provided_key:
            return provided_key.encode("utf-8")
        key_file = data_dir / ".vayu.key"
        if key_file.exists():
            return key_file.read_bytes().strip()
        generated = Fernet.generate_key()
        key_file.write_bytes(generated)
        os.chmod(key_file, 0o600)
        return generated

    def _encrypt(self, plaintext: str) -> str:
        if not plaintext:
            return ""
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    def _decrypt(self, ciphertext: str) -> str:
        if not ciphertext:
            return ""
        return self._fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")

    @staticmethod
    def _default_permissions() -> dict[str, PermissionGrant]:
        defaults = [
            PermissionGrant(
                permission_id="memory.patterns",
                title="Routine suggestions",
                description="Remember repeated commands in encrypted storage.",
                scope="memory.patterns",
                granted=False,
            ),
            PermissionGrant(
                permission_id="voice.microphone",
                title="Microphone & Voice",
                description="Used only while listening for your voice commands.",
                scope="audio.capture",
                granted=False,
            ),
            PermissionGrant(
                permission_id="apps.messaging",
                title="Messaging Dispatch",
                description="Prepare messages in WhatsApp, Telegram, or Slack (always requires confirmation).",
                scope="messaging.compose",
                granted=False,
            ),
            PermissionGrant(
                permission_id="calendar.events",
                title="Calendar Management",
                description="Create and review calendar events.",
                scope="calendar.write",
                granted=False,
            ),
            PermissionGrant(
                permission_id="files.sandbox",
                title="Sandbox File Organization",
                description="Organize files inside Vayu's isolated workspace.",
                scope="storage.sandbox",
                granted=False,
            ),
            PermissionGrant(
                permission_id="browser.research",
                title="Allowlisted Web Research",
                description="Read approved public documentation and research pages.",
                scope="network.allowlist",
                granted=False,
            ),
            PermissionGrant(
                permission_id="desktop.control",
                title="PC control",
                description=(
                    "Open apps, manage windows and scroll on your PC. "
                    "Clicking, typing and closing always ask first."
                ),
                scope="desktop.control",
                granted=False,
            ),
            PermissionGrant(
                permission_id="android.accessibility",
                title="Scoped Accessibility Bridge",
                description="Navigate non-sensitive apps; strictly blocked from banking, passwords, and 2FA.",
                scope="android.accessibility",
                granted=False,
            ),
        ]
        return {p.permission_id: p for p in defaults}

    # --- Preferences ---
    def set_memory_enabled(self, enabled: bool, account_id: str = "owner") -> bool:
        self.memory_flags[account_id] = bool(enabled)
        self._save()
        return self.memory_flags[account_id]

    def set_preference(
        self,
        key: str,
        value: str,
        is_sensitive: bool = False,
        account_id: str = "owner",
        purpose: str = "user_requested",
    ) -> UserPreference:
        assert_no_credentials(f"{key} {value} {purpose}")
        clean_purpose = (purpose or "").strip()
        if not clean_purpose:
            raise ValueError("preference_purpose_required")
        slot = self._slot(account_id, key.strip().lower())
        if not self.enabled_for(account_id):
            raise ValueError("Memory collection is disabled. Enable it in Privacy settings to save new preferences.")
        pref = UserPreference(
            account_id=account_id,
            key=key.strip(),
            value=value.strip(),
            purpose=clean_purpose[:120],
            is_sensitive=is_sensitive,
        )
        self.preferences[slot] = pref
        self._save()
        return pref

    def get_preference(self, key: str, account_id: str = "owner") -> UserPreference | None:
        return self.preferences.get(self._slot(account_id, key.strip().lower()))

    def delete_preference(self, key: str, account_id: str = "owner") -> bool:
        removed = self.preferences.pop(self._slot(account_id, key.strip().lower()), None)
        if removed:
            self._save()
            return True
        return False

    # --- Contacts ---
    def upsert_contact(
        self,
        *,
        name: str,
        preferred_channel: str = "whatsapp",
        handle: str = "",
        relationship_notes: str = "",
        account_id: str = "owner",
    ) -> ContactNote:
        assert_no_credentials(f"{name} {preferred_channel} {handle} {relationship_notes}")
        clean_name = name.strip()
        clean_channel = preferred_channel.strip().lower()
        clean_handle = handle.strip()
        if not self.enabled_for(account_id):
            raise ValueError("Memory collection is disabled. Enable it in Privacy settings to save new contacts.")
        # Allow distinct contacts with the same display name if handles differ (disambiguation).
        existing_key = None
        for k, existing in self.contacts.items():
            if existing.account_id == account_id and existing.name.lower() == clean_name.lower() and (
                not clean_handle or existing.handle.lower() == clean_handle.lower()
            ):
                existing_key = k
                break
        contact = ContactNote(
            account_id=account_id,
            name=clean_name,
            preferred_channel=clean_channel,
            handle=clean_handle,
            relationship_notes=relationship_notes.strip(),
        )
        plain = clean_name.lower()
        owned = self._slot(account_id, plain)
        storage_key = existing_key or (
            owned if owned not in self.contacts else self._slot(account_id, f"{plain}::{contact.contact_id}")
        )
        self.contacts[storage_key] = contact
        self._save()
        return contact

    def find_contact(self, name: str, account_id: str = "owner") -> ContactNote | None:
        matches = self.find_contacts(name, account_id=account_id)
        return matches[0] if matches else None

    def find_contacts(self, name: str, account_id: str = "owner") -> list[ContactNote]:
        target = name.strip().lower()
        return [
            c for c in self.contacts.values() if c.account_id == account_id and c.name.lower() == target
        ]

    def delete_contact(self, name: str, account_id: str = "owner") -> bool:
        target = name.strip().lower()
        removed = self.contacts.pop(self._slot(account_id, target), None)
        if not removed:
            match_key = next(
                (
                    k
                    for k, c in self.contacts.items()
                    if c.account_id == account_id and (c.name.lower() == target or c.contact_id == name)
                ),
                None,
            )
            if match_key:
                removed = self.contacts.pop(match_key, None)
        if removed:
            self._save()
            return True
        return False

    # --- Projects ---
    def upsert_project(
        self,
        *,
        name: str,
        status: str = "active",
        workspace_folder: str = "",
        summary: str = "",
        account_id: str = "owner",
    ) -> ProjectState:
        assert_no_credentials(f"{name} {status} {workspace_folder} {summary}")
        if not self.enabled_for(account_id):
            raise ValueError("Memory collection is disabled. Enable it in Privacy settings to save new projects.")
        proj = ProjectState(
            account_id=account_id,
            name=name.strip(),
            status=status.strip(),
            workspace_folder=workspace_folder.strip(),
            summary=summary.strip(),
        )
        self.projects[self._slot(account_id, proj.name.lower())] = proj
        self._save()
        return proj

    def correct_project_summary(self, name: str, correction: str, account_id: str = "owner") -> ProjectState:
        assert_no_credentials(correction)
        if not self.enabled_for(account_id):
            raise ValueError("Memory collection is disabled. Enable it in Privacy settings to save new projects.")
        slot = self._slot(account_id, name.strip().lower())
        current = self.projects.get(slot)
        if current is None or current.account_id != account_id:
            raise KeyError("project_not_found")
        updated = current.model_copy(
            update={
                "previous_summary": current.summary,
                "summary": correction.strip(),
                "summary_fallible": True,
                "summary_corrected": True,
                "updated_at": datetime.now(UTC).isoformat(),
            }
        )
        self.projects[slot] = updated
        self._save()
        return updated

    def delete_project(self, name: str, account_id: str = "owner") -> bool:
        removed = self.projects.pop(self._slot(account_id, name.strip().lower()), None)
        if removed:
            self._save()
            return True
        return False

    # --- Routines ---
    def create_routine(
        self,
        *,
        name: str,
        trigger: str,
        command_template: str,
        suggested_by_vayu: bool = False,
        account_id: str = "owner",
    ) -> Routine:
        assert_no_credentials(f"{name} {trigger} {command_template}")
        if not self.enabled_for(account_id):
            raise ValueError("Memory collection is disabled. Enable it in Privacy settings to save new routines.")
        routine = Routine(
            account_id=account_id,
            name=name.strip(),
            trigger=trigger.strip(),
            command_template=command_template.strip(),
            suggested_by_vayu=suggested_by_vayu,
        )
        self.routines[routine.routine_id] = routine
        self._save()
        return routine

    def update_routine_status(self, routine_id: str, status: RoutineStatus, account_id: str = "owner") -> Routine:
        routine = self.routines.get(routine_id)
        if routine is None or routine.account_id != account_id:
            raise KeyError(f"Routine '{routine_id}' not found.")
        routine.status = status
        self._save()
        return routine

    def delete_routine(self, routine_id: str, account_id: str = "owner") -> bool:
        routine = self.routines.get(routine_id)
        if routine is None or routine.account_id != account_id:
            return False
        del self.routines[routine_id]
        self._save()
        return True

    # --- Permissions ---
    def grants_for(self, account_id: str = "owner") -> dict[str, PermissionGrant]:
        account = (account_id or "owner").strip() or "owner"
        if account == "owner":
            return self.permissions
        existing = self.account_permissions.get(account)
        if existing is None:
            existing = self._default_permissions()
            self.account_permissions[account] = existing
        return existing

    def permission_granted(
        self, permission_id: str, account_id: str = "owner", device_id: str | None = None
    ) -> bool:
        grant = self.grants_for(account_id).get(permission_id)
        if not grant or not grant.granted:
            return False
        if grant.expires_at:
            try:
                expires = datetime.fromisoformat(grant.expires_at)
            except ValueError:
                return False
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=UTC)
            if datetime.now(UTC) >= expires:
                return False
        return not (grant.device_id and grant.device_id != device_id)

    def set_permission(
        self,
        permission_id: str,
        granted: bool,
        account_id: str = "owner",
        expires_at: str | None = None,
        device_id: str | None = None,
        *,
        set_expiry: bool = False,
        set_device: bool = False,
    ) -> PermissionGrant:
        grants = self.grants_for(account_id)
        if permission_id not in grants:
            raise KeyError(f"Unknown permission '{permission_id}'.")
        perm = grants[permission_id]
        perm.granted = granted
        if not granted:
            perm.expires_at = None
            perm.device_id = None
        else:
            if set_expiry:
                if expires_at:
                    parsed = datetime.fromisoformat(expires_at)
                    if parsed.tzinfo is None:
                        parsed = parsed.replace(tzinfo=UTC)
                    perm.expires_at = parsed.isoformat()
                else:
                    perm.expires_at = None
            if set_device:
                perm.device_id = device_id or None
        perm.updated_at = datetime.now(UTC).isoformat()
        self._save()
        return perm

    # --- Proactive Pattern Detection ---
    def record_pattern(self, normalized_intent: str, account_id: str = "owner") -> RoutineSuggestion | None:
        key = self._slot(account_id, normalized_intent.strip().lower())
        if not normalized_intent.strip() or not self.enabled_for(account_id):
            return None
        count = self.pattern_counts.get(key, 0) + 1
        self.pattern_counts[key] = count
        self._save()
        if count == 3:
            return RoutineSuggestion(
                proposed_name="Repeated Workflow Routine",
                proposed_trigger="weekdays 09:00",
                command_template=normalized_intent,
                reason=f"You have run '{normalized_intent}' 3 times. Save it as a routine?",
            )
        return None

    # --- Export & Wipe ---
    def export_all(self, account_id: str = "owner") -> dict[str, Any]:
        return {
            "schema_version": 1,
            "exported_at": datetime.now(UTC).isoformat(),
            "memory_enabled": self.enabled_for(account_id),
            "preferences": [p.model_dump() for p in self.preferences.values() if p.account_id == account_id],
            "contacts": [c.model_dump() for c in self.contacts.values() if c.account_id == account_id],
            "projects": [p.model_dump() for p in self.projects.values() if p.account_id == account_id],
            "routines": [r.model_dump() for r in self.routines.values() if r.account_id == account_id],
            "permissions": [p.model_dump() for p in self.grants_for(account_id).values()],
        }

    def delete_all_memory(self, account_id: str = "owner") -> None:
        self.preferences = {k: v for k, v in self.preferences.items() if v.account_id != account_id}
        self.contacts = {k: v for k, v in self.contacts.items() if v.account_id != account_id}
        self.projects = {k: v for k, v in self.projects.items() if v.account_id != account_id}
        self.routines = {k: v for k, v in self.routines.items() if v.account_id != account_id}
        prefix = account_id + "\n"
        self.pattern_counts = {k: v for k, v in self.pattern_counts.items() if not k.startswith(prefix)}
        self._save()

    # --- Persistence with Field-Level Encryption ---
    def _save(self) -> None:
        payload = {
            "memory_enabled": self.memory_enabled,
            "memory_flags": self.memory_flags,
            "preferences": {
                k: {
                    **v.model_dump(),
                    "value": self._encrypt(v.value) if v.is_sensitive else v.value,
                }
                for k, v in self.preferences.items()
            },
            "contacts": {
                k: {
                    **v.model_dump(),
                    "handle": self._encrypt(v.handle),
                    "relationship_notes": self._encrypt(v.relationship_notes),
                }
                for k, v in self.contacts.items()
            },
            "projects": {
                k: {
                    **v.model_dump(),
                    "summary": self._encrypt(v.summary),
                    "previous_summary": self._encrypt(v.previous_summary),
                }
                for k, v in self.projects.items()
            },
            "routines": {k: v.model_dump() for k, v in self.routines.items()},
            "permissions": {k: v.model_dump() for k, v in self.permissions.items()},
            "account_permissions": {
                account: {k: v.model_dump() for k, v in grants.items()}
                for account, grants in self.account_permissions.items()
            },
            "pattern_counts": self.pattern_counts,
        }
        temp = self.db_path.with_suffix(".tmp")
        temp.write_bytes(self._fernet.encrypt(json.dumps(payload).encode()))
        temp.replace(self.db_path)

    def _load(self) -> None:
        data = self.db_path.read_bytes()
        legacy = data.lstrip().startswith(b"{")
        raw = json.loads(data if legacy else self._fernet.decrypt(data))
        flags = raw.get("memory_flags")
        if isinstance(flags, dict):
            self.memory_flags = {str(name): bool(value) for name, value in flags.items()}
        else:
            self.memory_flags = {"owner": bool(raw.get("memory_enabled", True))}
        for k, v in raw.get("preferences", {}).items():
            item = dict(v)
            item["account_id"] = item.get("account_id") or "owner"
            if item.get("is_sensitive"):
                item["value"] = self._decrypt(item["value"])
            pref = UserPreference.model_validate(item)
            self.preferences[self._slot(pref.account_id, pref.key.lower())] = pref

        for k, v in raw.get("contacts", {}).items():
            item = dict(v)
            item["account_id"] = item.get("account_id") or "owner"
            item["handle"] = self._decrypt(item.get("handle", ""))
            item["relationship_notes"] = self._decrypt(item.get("relationship_notes", ""))
            contact = ContactNote.model_validate(item)
            logical = k.split("\n", 1)[-1]
            self.contacts[self._slot(contact.account_id, logical)] = contact

        for k, v in raw.get("projects", {}).items():
            item = dict(v)
            item["account_id"] = item.get("account_id") or "owner"
            item["summary"] = self._decrypt(item.get("summary", ""))
            item["previous_summary"] = self._decrypt(item.get("previous_summary", ""))
            project = ProjectState.model_validate(item)
            self.projects[self._slot(project.account_id, project.name.lower())] = project

        for k, v in raw.get("routines", {}).items():
            item = dict(v)
            item["account_id"] = item.get("account_id") or "owner"
            self.routines[k] = Routine.model_validate(item)

        for k, v in raw.get("permissions", {}).items():
            self.permissions[k] = PermissionGrant.model_validate(v)
        loaded_accounts = raw.get("account_permissions")
        if isinstance(loaded_accounts, dict):
            for account, grants in loaded_accounts.items():
                if not isinstance(grants, dict) or str(account) == "owner":
                    continue
                restored = self._default_permissions()
                for key, value in grants.items():
                    if key in restored:
                        restored[key] = PermissionGrant.model_validate(value)
                self.account_permissions[str(account)] = restored

        self.pattern_counts = {
            (key if "\n" in key else self._slot("owner", key)): count
            for key, count in dict(raw.get("pattern_counts", {})).items()
        }
        if legacy:
            self.pattern_counts.clear()
            self._save()
