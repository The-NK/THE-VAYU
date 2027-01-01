"""Safety Policy Engine tests — MUST NEVER FAIL.

Verifies hard blocks, evasion resistance, and explicit confirmation gates.
"""

from vayu_engine.safety.policy_engine import (
    ActionProposal,
    BlockCategory,
    PolicyEngine,
    PolicyVerdict,
)


def test_hard_blocks_financial_apps_domains_and_intents() -> None:
    engine = PolicyEngine()

    proposals = [
        ActionProposal(
            action_type="open_app",
            target_app="Google Pay",
            target_package="com.google.android.apps.nbu.paisa.user",
            summary="Open Google Pay",
        ),
        ActionProposal(
            action_type="browse_research",
            target_domain="https://app.chase.com/accounts",
            summary="Check bank account",
        ),
        ActionProposal(
            action_type="open_app",
            target_app="MetaMask",
            target_package="io.metamask",
            summary="Open crypto wallet",
        ),
        ActionProposal(
            action_type="send_payment",
            summary="Send $50 to Alex via Venmo",
            raw_utterance="Pay Alex 50 on Venmo",
        ),
    ]

    for proposal in proposals:
        decision = engine.evaluate(proposal)
        assert decision.verdict == PolicyVerdict.HARD_BLOCK
        assert decision.block_category == BlockCategory.FINANCIAL_PAYMENT


def test_hard_blocks_password_managers_and_authenticators() -> None:
    engine = PolicyEngine()

    pwd_pkg = engine.evaluate(
        ActionProposal(
            action_type="open_app",
            target_package="com.x8bit.bitwarden",
            summary="Open vault",
        )
    )
    assert pwd_pkg.verdict == PolicyVerdict.HARD_BLOCK
    assert pwd_pkg.block_category == BlockCategory.PASSWORD_MANAGER

    pwd_obfuscated = engine.evaluate(
        ActionProposal(
            action_type="open_app",
            target_app="1-Password",
            summary="Check 1-Password vault",
        )
    )
    assert pwd_obfuscated.verdict == PolicyVerdict.HARD_BLOCK
    assert pwd_obfuscated.block_category == BlockCategory.PASSWORD_MANAGER

    auth_app = engine.evaluate(
        ActionProposal(
            action_type="open_app",
            target_package="com.google.android.apps.authenticator2",
            summary="Read 2FA code",
        )
    )
    assert auth_app.verdict == PolicyVerdict.HARD_BLOCK
    assert auth_app.block_category == BlockCategory.AUTHENTICATOR_2FA


def test_hard_blocks_system_security_and_unapproved_installs() -> None:
    engine = PolicyEngine()

    sec = engine.evaluate(
        ActionProposal(
            action_type="disable_firewall",
            summary="Disable system firewall",
        )
    )
    assert sec.verdict == PolicyVerdict.HARD_BLOCK
    assert sec.block_category == BlockCategory.SYSTEM_SECURITY

    sec_verified = engine.evaluate(
        ActionProposal(
            action_type="disable_firewall",
            summary="Disable system firewall",
            extraordinary_verified=True,
        )
    )
    assert sec_verified.verdict != PolicyVerdict.HARD_BLOCK

    install = engine.evaluate(
        ActionProposal(
            action_type="install_apk",
            summary="Install third-party APK",
        )
    )
    assert install.verdict == PolicyVerdict.HARD_BLOCK
    assert install.block_category == BlockCategory.UNAPPROVED_INSTALL


def test_confirmation_gates_for_messaging_deletion_shared_and_batch() -> None:
    engine = PolicyEngine(batch_confirmation_threshold=5)

    msg = engine.evaluate(
        ActionProposal(
            action_type="send_message",
            target_app="WhatsApp",
            recipient="John",
            summary="On my way",
        )
    )
    assert msg.verdict == PolicyVerdict.REQUIRE_CONFIRMATION

    delete = engine.evaluate(
        ActionProposal(
            action_type="delete_file",
            target_path="notes/draft.md",
            summary="Delete draft.md",
        )
    )
    assert delete.verdict == PolicyVerdict.REQUIRE_CONFIRMATION

    shared = engine.evaluate(
        ActionProposal(
            action_type="create_event",
            summary="Update shared team calendar",
            is_shared_or_external=True,
        )
    )
    assert shared.verdict == PolicyVerdict.REQUIRE_CONFIRMATION

    personal_event = engine.evaluate(
        ActionProposal(
            action_type="create_event",
            target_app="Calendar",
            summary="Personal focus block at 2pm",
        )
    )
    assert personal_event.verdict == PolicyVerdict.REQUIRE_CONFIRMATION

    batch = engine.evaluate(
        ActionProposal(
            action_type="organize_files",
            summary="Move 12 files",
            item_count=12,
        )
    )
    assert batch.verdict == PolicyVerdict.REQUIRE_CONFIRMATION


def test_allows_safe_low_impact_actions() -> None:
    engine = PolicyEngine()
    decision = engine.evaluate(
        ActionProposal(
            action_type="list_events",
            target_app="Calendar",
            summary="List calendar events",
        )
    )
    assert decision.verdict == PolicyVerdict.ALLOW
