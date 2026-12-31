"""Tests for encrypted MemoryStore, credential rejection, and AuditLogger redaction."""

from pathlib import Path

from vayu_engine.audit.logger import AuditLogger, AuditOutcome
from vayu_engine.models.memory import (
    CredentialStorageForbiddenError,
    MemoryStore,
    RoutineStatus,
)
from vayu_engine.safety.policy_engine import PolicyVerdict, RiskLevel


def test_memory_encrypts_sensitive_fields_and_supports_export_and_wipe(tmp_path: Path) -> None:
    db_path = tmp_path / "memory_store.json"
    store = MemoryStore(db_path)

    store.set_preference("home_city", "Bengaluru", is_sensitive=True)
    store.upsert_contact(
        name="Maya",
        preferred_channel="slack",
        handle="@maya.design",
        relationship_notes="Lead product architect on Project Horizon",
    )
    store.upsert_project(
        name="Horizon",
        summary="Confidential Q1 launch checklist",
    )

    raw_disk = db_path.read_text(encoding="utf-8")
    assert "Bengaluru" not in raw_disk
    assert "@maya.design" not in raw_disk
    assert "Confidential Q1 launch checklist" not in raw_disk

    # Reload from disk and verify transparent decryption
    reloaded = MemoryStore(db_path)
    assert reloaded.get_preference("home_city").value == "Bengaluru"
    assert reloaded.find_contact("Maya").handle == "@maya.design"
    assert reloaded.export_all()["projects"][0]["summary"] == "Confidential Q1 launch checklist"

    exported = reloaded.export_all()
    assert len(exported["contacts"]) == 1

    reloaded.delete_all_memory()
    assert reloaded.export_all()["contacts"] == []
    assert reloaded.export_all()["preferences"] == []


def test_memory_forbids_storing_credentials_or_payment_cards(tmp_path: Path) -> None:
    store = MemoryStore(tmp_path / "memory_store.json")

    for forbidden in (
        "My bank password is hunter2",
        "Card number 4111 1111 1111 1111",
        "Recovery phrase alpha beta gamma",
    ):
        try:
            store.set_preference("note", forbidden)
            assert False, f"Expected CredentialStorageForbiddenError for: {forbidden}"
        except CredentialStorageForbiddenError:
            pass


def test_routines_lifecycle(tmp_path: Path) -> None:
    store = MemoryStore(tmp_path / "memory_store.json")
    routine = store.create_routine(
        name="Morning Tidy",
        trigger="weekdays 08:30",
        command_template="Organize workspace files",
    )
    assert routine.status == RoutineStatus.ACTIVE

    paused = store.update_routine_status(routine.routine_id, RoutineStatus.PAUSED)
    assert paused.status == RoutineStatus.PAUSED
    assert store.delete_routine(routine.routine_id) is True


def test_audit_logger_redacts_sensitive_metadata(tmp_path: Path) -> None:
    logger = AuditLogger(tmp_path / "audit.jsonl")
    entry = logger.record(
        session_id="s1",
        device="android",
        action_type="send_message",
        summary="Sent Slack message",
        verdict=PolicyVerdict.REQUIRE_CONFIRMATION,
        risk_level=RiskLevel.HIGH,
        rule_id="CONFIRM_OUTBOUND_MESSAGE",
        outcome=AuditOutcome.EXECUTED,
        reason="Confirmed by user",
        metadata={"api_token": "secret123", "channel": "Slack"},
    )
    assert entry.metadata["api_token"] == "[REDACTED]"
    assert entry.metadata["channel"] == "Slack"
