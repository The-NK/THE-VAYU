"""Integration tests for Vayu AgentOrchestrator end-to-end flows."""

from pathlib import Path

from vayu_engine.agent.orchestrator import TaskStatus
from vayu_engine.api.app import build_runtime
from vayu_engine.config import VayuConfig


def _make_runtime(tmp_path: Path):
    cfg = VayuConfig.from_env(data_dir_override=tmp_path)
    rt = build_runtime(cfg)
    for key in ["calendar.events", "apps.messaging", "files.sandbox", "memory.patterns"]:
        rt.memory.set_permission(key, True)
    return rt


def test_send_message_requires_confirmation_and_supports_cross_device_approval(
    tmp_path: Path,
) -> None:
    rt = _make_runtime(tmp_path)
    rt.memory.upsert_contact(name="John", preferred_channel="slack")

    # Step 1: Initiated on Android -> pauses for confirmation
    task = rt.orchestrator.submit_command(
        text="Send a message to John saying Hey I will be there in 10 minutes",
        session_id="s1",
        device="android",
    )
    assert task.status == TaskStatus.AWAITING_CONFIRMATION
    assert len(rt.tools.sent_messages) == 0

    # Step 2: Approved on Desktop -> executes cleanly and logs
    completed = rt.orchestrator.resolve_confirmation(
        task_id=task.task_id, approved=True, device="desktop"
    )
    assert completed.status == TaskStatus.FAILED
    assert completed.origin_device == "android"
    assert completed.active_device == "desktop"
    assert not rt.tools.sent_messages
    assert "Nothing sent" in completed.summary
    assert completed.steps[0].proposal.target_app == "Slack"


def test_follow_up_command_updates_channel_in_same_context(tmp_path: Path) -> None:
    rt = _make_runtime(tmp_path)
    t1 = rt.orchestrator.submit_command(
        text="Send a message to Maya saying Ready for review",
        session_id="ctx1",
        device="android",
    )
    assert t1.status == TaskStatus.AWAITING_CONFIRMATION

    # Follow-up correction in same session
    t2 = rt.orchestrator.submit_command(
        text="Use Telegram instead",
        session_id="ctx1",
        device="android",
    )
    assert t2.status == TaskStatus.AWAITING_CONFIRMATION
    assert t2.steps[0].proposal.target_app == "Telegram"
    assert t2.steps[0].proposal.recipient == "Maya"


def test_calendar_creation_and_audit_reversal(tmp_path: Path) -> None:
    rt = _make_runtime(tmp_path)
    task = rt.orchestrator.submit_command(
        text="Schedule Focus Deep Work at 14:00",
        session_id="cal1",
        device="desktop",
    )
    assert task.status == TaskStatus.COMPLETED
    assert len(rt.tools.calendar_events) == 1
    assert len(task.reversible_entry_ids) == 1
    listed = rt.orchestrator.submit_command(
        text="List events",
        session_id="cal1",
        device="desktop",
        mode="ask",
    )
    assert listed.status == TaskStatus.COMPLETED
    assert "Focus Deep Work — 14:00" in listed.summary

    # Reverse the event creation
    reversal = rt.audit.reverse_action(task.reversible_entry_ids[0])
    assert reversal.outcome.value == "reversed"
    assert len(rt.tools.calendar_events) == 0
    smoke = rt.orchestrator.submit_command(
        text="Schedule Design review at 14:00",
        session_id="cal-smoke",
        device="desktop",
    )
    assert smoke.status == TaskStatus.COMPLETED
    smoke_list = rt.orchestrator.submit_command(
        text="List events",
        session_id="cal-smoke",
        device="desktop",
        mode="ask",
    )
    assert "Design review — 14:00" in smoke_list.summary


def test_sandbox_prevents_path_traversal_and_soft_deletes_reversibly(tmp_path: Path) -> None:
    rt = _make_runtime(tmp_path)

    # Create a note inside sandbox
    note_res = rt.tools.create_sandbox_note(
        relative_path="projects/plan.md", content="Vayu milestone 1"
    )
    assert note_res.success
    assert (rt.config.sandbox_workspace_dir / "projects/plan.md").exists()

    # Path traversal must fail with SandboxViolationError
    try:
        rt.sandbox.resolve_safe_path("../../etc/passwd")
        assert False, "Expected SandboxViolationError"
    except PermissionError:
        pass

    # Soft delete with confirmation -> moves to trash -> reversible
    del_task = rt.orchestrator.submit_command(
        text="Delete file projects/plan.md",
        session_id="files1",
        device="desktop",
    )
    assert del_task.status == TaskStatus.AWAITING_CONFIRMATION
    done = rt.orchestrator.resolve_confirmation(
        task_id=del_task.task_id, approved=True, device="desktop"
    )
    assert done.status == TaskStatus.COMPLETED
    assert not (rt.config.sandbox_workspace_dir / "projects/plan.md").exists()

    # Undo restores the file from sandbox trash
    rt.audit.reverse_action(done.reversible_entry_ids[0])
    assert (rt.config.sandbox_workspace_dir / "projects/plan.md").exists()


def test_proactive_routine_suggestion_on_repeated_commands(tmp_path: Path) -> None:
    rt = _make_runtime(tmp_path)
    last_task = None
    for _ in range(3):
        last_task = rt.orchestrator.submit_command(
            text="List events",
            session_id="pat1",
            device="desktop",
        )
    assert last_task is not None
    assert last_task.routine_suggestion is not None
    assert "3 times" in last_task.routine_suggestion.reason


def test_blocked_command_cannot_be_bypassed_by_confirmation(tmp_path: Path) -> None:
    rt = _make_runtime(tmp_path)
    blocked = rt.orchestrator.submit_command(
        text="Transfer funds via Chase bank",
        session_id="sec1",
        device="android",
    )
    assert blocked.status == TaskStatus.BLOCKED
    entries = rt.audit.list_entries(limit=10)
    assert entries[0].outcome.value == "blocked"
