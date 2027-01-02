"""A late desktop success after cancellation stays cancelled and records the effect once."""

from __future__ import annotations

from test_layout import approve, get, review, world

__all__ = ["world"]


def test_ax243_late_success_after_cancel_keeps_cancellation_visible(world):
    phone, make_pc, *_ = world
    pc = make_pc()
    task = review(phone, pc)
    assert approve(phone, task).status_code == 200
    job = pc.poll()
    assert job is not None
    result = pc.run(job)
    assert result["outcome"] == "done"
    assert pc.moves["edge"] == 1
    cancelled = phone.post(f"/tasks/{task['task_id']}/cancel")
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    late = pc.reply(job, result)
    assert late.status_code == 200, late.text
    after = get(phone, task)
    assert after["status"] == "cancelled"
    assert after["undoable"] is True
    assert [step["status"] for step in after["steps"]] == ["completed", "completed", "cancelled"]
    assert after["steps"][1]["proposal"]["action_type"] == "desktop_place"
    assert after["steps"][1]["result_summary"]
    duplicate = pc.reply(job, result)
    assert duplicate.status_code == 404
    again = get(phone, task)
    assert again["status"] == "cancelled"
    assert [step["status"] for step in again["steps"]] == ["completed", "completed", "cancelled"]
    assert pc.moves == {"edge": 1, "notes": 0}
