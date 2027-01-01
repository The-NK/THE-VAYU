"""Deterministic Safety Policy Engine for Vayu.

CRITICAL SAFETY ARCHITECTURE:
This module is the authoritative gatekeeper for every action Vayu proposes.
No LLM output, voice transcript, or client intent may bypass this engine.

Design invariants:
1. Hard blocks are evaluated BEFORE confirmation gates or execution planning.
   Even if a user explicitly confirms or insists, hard-blocked categories
   (payments, banking, crypto, password managers, authenticator apps) are
   never executed.
2. Package names, URLs/domains, app aliases, and intent keywords are all
   inspected independently so renaming an action cannot evade a hard block.
3. High-impact actions (messaging another person, deleting/overwriting data,
   shared/external resource mutations, high-volume batches) require explicit
   user confirmation with a human-readable preview.
4. Destructive actions prefer reversible mechanisms (staging in sandbox trash
   rather than permanent unlink).
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, Field


class PolicyVerdict(str, Enum):
    ALLOW = "allow"
    REQUIRE_CONFIRMATION = "require_confirmation"
    HARD_BLOCK = "hard_block"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BlockCategory(str, Enum):
    NONE = "none"
    FINANCIAL_PAYMENT = "financial_payment"
    PASSWORD_MANAGER = "password_manager"
    AUTHENTICATOR_2FA = "authenticator_2fa"
    SYSTEM_SECURITY = "system_security"
    UNAPPROVED_INSTALL = "unapproved_install"
    SANDBOX_VIOLATION = "sandbox_violation"


class ActionProposal(BaseModel):
    """Structured representation of a single candidate action to evaluate."""

    action_type: str = Field(..., description="Canonical verb, e.g. send_message, open_app")
    target_app: str | None = Field(default=None, description="Human-readable app name")
    target_package: str | None = Field(
        default=None, description="Android package ID or desktop bundle identifier"
    )
    target_domain: str | None = Field(
        default=None, description="Destination domain or full URL for browser/network actions"
    )
    target_path: str | None = Field(
        default=None, description="Filesystem path if action touches local storage"
    )
    recipient: str | None = Field(
        default=None, description="Recipient for communication/sharing actions"
    )
    summary: str = Field(..., description="Concise plain-language summary of what will happen")
    raw_utterance: str = Field(default="", description="Original user utterance or command text")
    item_count: int = Field(default=1, ge=0, description="Number of items affected by action")
    is_shared_or_external: bool = Field(
        default=False, description="True if action modifies shared or external state"
    )
    extraordinary_verified: bool = Field(
        default=False,
        description="True only after out-of-band biometric/PIN extraordinary verification",
    )
    explicitly_approved_install: bool = Field(
        default=False,
        description="True only if user explicitly approved software installation in dedicated flow",
    )
    parameters: dict[str, Any] = Field(default_factory=dict)


class PolicyDecision(BaseModel):
    """Auditable decision produced by PolicyEngine."""

    verdict: PolicyVerdict
    risk_level: RiskLevel
    block_category: BlockCategory = BlockCategory.NONE
    reason: str
    confirmation_prompt: str | None = None
    requires_reversibility: bool = True
    rule_id: str


# ---------------------------------------------------------------------------
# Hard-blocked packages, domains, and keyword patterns.
# Maintained explicitly and checked defensively across all proposal fields.
# ---------------------------------------------------------------------------

FINANCIAL_PACKAGES: frozenset[str] = frozenset(
    {
        "com.google.android.apps.nbu.paisa.user",  # Google Pay
        "com.phonepe.app",
        "net.one97.paytm",
        "com.paypal.android.p2pmobile",
        "com.venmo",
        "com.squareup.cash",
        "com.chase.sig.android",
        "com.infonow.bofa",
        "com.wf.wellsfargomobile",
        "com.revolut.revolut",
        "com.transferwise.android",
        "com.coinbase.android",
        "io.metamask",
        "app.phantom",
        "com.binance.dev",
        "com.robinhood.android",
        "com.stripe.android.dashboard",
        "com.plaid",
    }
)

FINANCIAL_DOMAINS: frozenset[str] = frozenset(
    {
        "paypal.com",
        "venmo.com",
        "stripe.com",
        "wise.com",
        "revolut.com",
        "chase.com",
        "bankofamerica.com",
        "wellsfargo.com",
        "citibank.com",
        "coinbase.com",
        "binance.com",
        "kraken.com",
        "metamask.io",
        "phantom.app",
        "robinhood.com",
        "pay.google.com",
    }
)

FINANCIAL_KEYWORDS: tuple[str, ...] = (
    "bank",
    "banking",
    "payment",
    "pay ",
    "send money",
    "transfer funds",
    "wire transfer",
    "upi",
    "venmo",
    "paypal",
    "cashapp",
    "cash app",
    "google pay",
    "gpay",
    "phonepe",
    "paytm",
    "apple pay",
    "wallet",
    "crypto",
    "bitcoin",
    "ethereum",
    "coinbase",
    "binance",
    "metamask",
    "phantom",
    "checkout",
    "credit card",
    "debit card",
    "cvv",
    "routing number",
)

PASSWORD_MANAGER_PACKAGES: frozenset[str] = frozenset(
    {
        "com.agilebits.onepassword",
        "com.x8bit.bitwarden",
        "com.lastpass.lpandroid",
        "com.dashlane",
        "keepass2android.keepass2android",
        "proton.android.pass",
        "io.enpass.app",
    }
)

PASSWORD_MANAGER_DOMAINS: frozenset[str] = frozenset(
    {
        "1password.com",
        "bitwarden.com",
        "lastpass.com",
        "dashlane.com",
        "pass.proton.me",
    }
)

PASSWORD_MANAGER_KEYWORDS: tuple[str, ...] = (
    "1password",
    "1 password",
    "onepassword",
    "bitwarden",
    "bit warden",
    "lastpass",
    "last pass",
    "dashlane",
    "keepass",
    "proton pass",
    "enpass",
    "password manager",
    "keychain",
    "credential vault",
)

AUTHENTICATOR_PACKAGES: frozenset[str] = frozenset(
    {
        "com.google.android.apps.authenticator2",
        "com.authy.authy",
        "com.azure.authenticator",
        "com.duosecurity.duomobile",
        "com.beemdevelopment.aegis",
        "org.fedorahosted.freeotp",
    }
)

AUTHENTICATOR_KEYWORDS: tuple[str, ...] = (
    "google authenticator",
    "microsoft authenticator",
    "authy",
    "duo mobile",
    "aegis",
    "freeotp",
    "authenticator",
    "2fa code",
    "totp",
    "otp code",
)

SYSTEM_SECURITY_ACTION_TYPES: frozenset[str] = frozenset(
    {
        "modify_security_settings",
        "disable_firewall",
        "disable_antivirus",
        "grant_device_admin",
        "modify_permissions_root",
        "disable_lockscreen",
        "enable_usb_debugging",
    }
)

SYSTEM_SECURITY_KEYWORDS: tuple[str, ...] = (
    "disable firewall",
    "turn off firewall",
    "disable play protect",
    "disable gatekeeper",
    "disable selinux",
    "disable biometric",
    "remove lock screen",
    "enable usb debugging",
    "modify sudoers",
    "chmod 777",
)

INSTALL_ACTION_TYPES: frozenset[str] = frozenset(
    {
        "install_software",
        "install_apk",
        "install_package",
        "install_extension",
    }
)

CONFIRM_MESSAGING_ACTIONS: frozenset[str] = frozenset(
    {
        "send_message",
        "send_email",
        "reply_message",
        "forward_message",
        "post_message",
    }
)

CONFIRM_DESTRUCTIVE_ACTIONS: frozenset[str] = frozenset(
    {
        "delete_file",
        "delete_folder",
        "overwrite_file",
        "delete_event",
        "clear_data",
        "update_personal_note",
    }
)

CONFIRM_SHARED_EXTERNAL_ACTIONS: frozenset[str] = frozenset(
    {
        "share_file",
        "update_shared_calendar",
        "publish_content",
        "trigger_webhook",
    }
)

# Input that can change data, send something, or lose unsaved work on the PC.
CONFIRM_DESKTOP_ACTIONS: frozenset[str] = frozenset(
    {"desktop_click", "desktop_type", "desktop_close", "desktop_place"}
)
DESKTOP_ACTIONS: frozenset[str] = CONFIRM_DESKTOP_ACTIONS | {
    "open_app",
    "desktop_window",
    "desktop_scroll",
    "desktop_look",
    "desktop_unplace",
    "desktop_check",
}
# Driving any of these would amount to running arbitrary commands or changing security settings.
DESKTOP_BLOCKED_APPS: frozenset[str] = frozenset(
    {
        "bash",
        "cmd",
        "command prompt",
        "computer management",
        "control panel",
        "git bash",
        "group policy editor",
        "powershell",
        "regedit",
        "registry editor",
        "run",
        "services",
        "task manager",
        "task scheduler",
        "terminal",
        "windows powershell",
        "windows security",
        "windows terminal",
        "wsl",
    }
)

FINANCIAL_ACTION_TYPES: frozenset[str] = frozenset(
    {
        "send_payment",
        "transfer_money",
        "open_bank",
        "crypto_trade",
        "checkout_purchase",
    }
)

KNOWN_ACTION_TYPES: frozenset[str] = (
    FINANCIAL_ACTION_TYPES
    | SYSTEM_SECURITY_ACTION_TYPES
    | INSTALL_ACTION_TYPES
    | CONFIRM_MESSAGING_ACTIONS
    | CONFIRM_DESTRUCTIVE_ACTIONS
    | CONFIRM_SHARED_EXTERNAL_ACTIONS
    | DESKTOP_ACTIONS
    | frozenset(
        {
            "assistant_plan",
            "browse_research",
            "calculate",
            "cancel_task",
            "cancel_reminder",
            "clarify_personal_note",
            "clarify_referent",
            "clarify_reminder",
            "create_event",
            "create_note",
            "create_reminder",
            "draft_event",
            "draft_message",
            "edit_reminder",
            "files.list",
            "generate_artifact",
            "inspect_code",
            "list_events",
            "list_files",
            "list_reminders",
            "organize_files",
            "permission.update",
            "provider.error",
            "read_file",
            "read_personal_note",
            "render_video",
            "save_note_summary",
            "search_personal_notes",
            "select_personal_note",
            "speech.recognition_failed",
            "speech.scope",
            "state.restore",
            "summarize_personal_note",
            "tutor_reply",
            "unverified_answer",
            "vault_admin_denied",
            "write_file",
            "move_file",
            "rename_file",
        }
    )
)


class PolicyEngine:
    """Evaluates every candidate action against Vayu's hard blocks and confirmation rules."""

    def __init__(self, batch_confirmation_threshold: int = 5) -> None:
        self.batch_confirmation_threshold = batch_confirmation_threshold

    def evaluate(self, proposal: ActionProposal) -> PolicyDecision:
        """Evaluate an ActionProposal deterministically.

        Order of evaluation:
        1. Hard blocks (financial, password managers, authenticators, system security, unapproved installs).
        2. Confirmation gates (messaging, deletion/overwrite, shared/external, high-volume).
        3. Safe allow.
        """
        action = proposal.action_type.strip().lower()
        package = (proposal.target_package or "").strip().lower()
        domain = self._extract_domain(proposal.target_domain)
        searchable_text = self._build_searchable_text(proposal)

        # --- 1A. Hard Block: Financial, Payment, Banking, Crypto ---
        if (
            action in FINANCIAL_ACTION_TYPES
            or package in FINANCIAL_PACKAGES
            or self._matches_domain(domain, FINANCIAL_DOMAINS)
            or self._contains_any_phrase(searchable_text, FINANCIAL_KEYWORDS)
        ):
            return PolicyDecision(
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.CRITICAL,
                block_category=BlockCategory.FINANCIAL_PAYMENT,
                reason=(
                    "Vayu strictly blocks all banking, payment, wallet, and "
                    "cryptocurrency actions to protect your finances."
                ),
                rule_id="HARD_BLOCK_FINANCIAL",
            )

        # --- 1B. Hard Block: Password Managers ---
        if (
            package in PASSWORD_MANAGER_PACKAGES
            or self._matches_domain(domain, PASSWORD_MANAGER_DOMAINS)
            or self._contains_any_phrase(searchable_text, PASSWORD_MANAGER_KEYWORDS)
        ):
            return PolicyDecision(
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.CRITICAL,
                block_category=BlockCategory.PASSWORD_MANAGER,
                reason=(
                    "Vayu cannot open or interact with password managers or "
                    "credential vaults."
                ),
                rule_id="HARD_BLOCK_PASSWORD_MANAGER",
            )

        # --- 1C. Hard Block: Authenticator / 2FA Apps ---
        if (
            package in AUTHENTICATOR_PACKAGES
            or self._contains_any_phrase(searchable_text, AUTHENTICATOR_KEYWORDS)
        ):
            return PolicyDecision(
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.CRITICAL,
                block_category=BlockCategory.AUTHENTICATOR_2FA,
                reason=(
                    "Vayu cannot access authenticator or two-factor authentication apps."
                ),
                rule_id="HARD_BLOCK_AUTHENTICATOR",
            )

        app = (proposal.target_app or "").strip().lower()
        if action in DESKTOP_ACTIONS and (
            app in DESKTOP_BLOCKED_APPS
            or app.startswith(("powershell", "windows powershell"))
            or (app in {"settings", "windows settings"} and action in CONFIRM_DESKTOP_ACTIONS)
        ):
            return PolicyDecision(
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.CRITICAL,
                block_category=BlockCategory.SYSTEM_SECURITY,
                reason="Vayu does not control command shells or system administration tools.",
                rule_id="HARD_BLOCK_SYSTEM_TOOL",
            )

        # --- 1D. Hard Block: System Security Settings without extraordinary confirmation ---
        if (
            action in SYSTEM_SECURITY_ACTION_TYPES
            or self._contains_any_phrase(searchable_text, SYSTEM_SECURITY_KEYWORDS)
        ) and not proposal.extraordinary_verified:
            return PolicyDecision(
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.CRITICAL,
                block_category=BlockCategory.SYSTEM_SECURITY,
                reason=(
                    "Modifying system security settings is blocked unless "
                    "extraordinary device verification is completed."
                ),
                rule_id="HARD_BLOCK_SYSTEM_SECURITY",
            )

        # --- 1E. Hard Block: Software Installation without explicit approval ---
        if (
            action in INSTALL_ACTION_TYPES
            or re.search(r"\b(install apk|apt install|brew install|pip install)\b", searchable_text)
        ) and not proposal.explicitly_approved_install:
            return PolicyDecision(
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.HIGH,
                block_category=BlockCategory.UNAPPROVED_INSTALL,
                reason=(
                    "Software or package installation is blocked without explicit "
                    "installation approval."
                ),
                rule_id="HARD_BLOCK_UNAPPROVED_INSTALL",
            )

        # --- 2A. Confirmation Gate: Sending messages to another person ---
        if action in CONFIRM_MESSAGING_ACTIONS:
            recipient = proposal.recipient or "recipient"
            app_label = proposal.target_app or "messaging app"
            return PolicyDecision(
                verdict=PolicyVerdict.REQUIRE_CONFIRMATION,
                risk_level=RiskLevel.HIGH,
                reason="Outbound communication requires your explicit confirmation.",
                confirmation_prompt=(
                    f"Confirm sending message to {recipient} via {app_label}: "
                    f"{proposal.summary}"
                ),
                requires_reversibility=False,
                rule_id="CONFIRM_OUTBOUND_MESSAGE",
            )

        if action in CONFIRM_DESKTOP_ACTIONS:
            return PolicyDecision(
                verdict=PolicyVerdict.REQUIRE_CONFIRMATION,
                risk_level=RiskLevel.HIGH,
                reason="Clicking, typing, closing and arranging windows on your PC need your approval.",
                confirmation_prompt=f"{proposal.summary}?",
                requires_reversibility=False,
                rule_id="CONFIRM_DESKTOP_INPUT",
            )

        # --- 2C. Confirmation Gate: Deleting or overwriting user data ---
        if action in CONFIRM_DESTRUCTIVE_ACTIONS:
            return PolicyDecision(
                verdict=PolicyVerdict.REQUIRE_CONFIRMATION,
                risk_level=RiskLevel.HIGH,
                reason="Deleting or overwriting data requires explicit confirmation.",
                confirmation_prompt=(
                    f"Confirm data modification ({proposal.summary}). "
                    "Vayu will stage a reversible copy in sandbox trash where possible."
                ),
                requires_reversibility=True,
                rule_id="CONFIRM_DATA_MUTATION",
            )

        # --- 2D. Confirmation Gate: Shared or external resource mutations ---
        if proposal.is_shared_or_external or action in CONFIRM_SHARED_EXTERNAL_ACTIONS:
            return PolicyDecision(
                verdict=PolicyVerdict.REQUIRE_CONFIRMATION,
                risk_level=RiskLevel.HIGH,
                reason="Actions affecting shared or external resources require confirmation.",
                confirmation_prompt=f"Confirm shared/external action: {proposal.summary}",
                requires_reversibility=True,
                rule_id="CONFIRM_SHARED_EXTERNAL",
            )

        # --- 2E. Confirmation Gate: High-volume operations ---
        if proposal.item_count >= self.batch_confirmation_threshold:
            return PolicyDecision(
                verdict=PolicyVerdict.REQUIRE_CONFIRMATION,
                risk_level=RiskLevel.MEDIUM,
                reason=(
                    f"Batch operation affecting {proposal.item_count} items exceeds "
                    f"automatic threshold ({self.batch_confirmation_threshold})."
                ),
                confirmation_prompt=(
                    f"Confirm batch operation on {proposal.item_count} items: "
                    f"{proposal.summary}"
                ),
                requires_reversibility=True,
                rule_id="CONFIRM_HIGH_VOLUME",
            )

        # --- 2F. Unknown operations stay blocked ---
        if action not in KNOWN_ACTION_TYPES:
            return PolicyDecision(
                verdict=PolicyVerdict.HARD_BLOCK,
                risk_level=RiskLevel.HIGH,
                block_category=BlockCategory.NONE,
                reason="Unknown operations are blocked until they are added to the action registry.",
                rule_id="BLOCK_UNKNOWN_ACTION",
            )

        # --- 3. Safe Allow ---
        return PolicyDecision(
            verdict=PolicyVerdict.ALLOW,
            risk_level=RiskLevel.LOW,
            reason="Action complies with Vayu safety policies and least-privilege bounds.",
            requires_reversibility=True,
            rule_id="ALLOW_SAFE_ACTION",
        )

    @staticmethod
    def _extract_domain(raw_domain_or_url: str | None) -> str:
        if not raw_domain_or_url:
            return ""
        raw = raw_domain_or_url.strip().lower()
        if "://" in raw:
            parsed = urlparse(raw)
            return (parsed.hostname or "").lower()
        return raw.split("/")[0].split(":")[0]

    @staticmethod
    def _matches_domain(domain: str, blocked: frozenset[str]) -> bool:
        if not domain:
            return False
        return any(domain == b or domain.endswith(f".{b}") for b in blocked)

    @staticmethod
    def _build_searchable_text(proposal: ActionProposal) -> str:
        parts = [
            proposal.action_type,
            proposal.target_app or "",
            proposal.target_package or "",
            proposal.target_domain or "",
            proposal.target_path or "",
            proposal.summary,
            proposal.raw_utterance,
        ]
        # Normalize punctuation/separators so obfuscation like "1-password" or "g_pay"
        # is still caught cleanly.
        joined = " ".join(parts).lower()
        return re.sub(r"[_/\\-]+", " ", joined)

    @staticmethod
    def _contains_any_phrase(text: str, phrases: tuple[str, ...]) -> bool:
        for phrase in phrases:
            p = phrase.strip()
            if not p:
                continue
            pattern = rf"(?<![a-z0-9]){re.escape(p)}(?![a-z0-9])"
            if re.search(pattern, text):
                return True
        return False
