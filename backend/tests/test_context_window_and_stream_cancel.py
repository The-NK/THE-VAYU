"""Bounded session context and cancellation before a streamed command runs."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.agent.orchestrator import AgentMode
from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
USER_KEY = "U" * 36


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    return cfg, app, owner, user


def test_session_context_keeps_eight_turns_and_summarizes_the_rest(world):
    cfg, app, owner, user = world
    last = None
    for index in range(10):
        last = owner.post(
            "/commands",
            json={"text": f"calculate {index} + 1", "mode": "ask", "session_id": "window"},
        ).json()
    window = last["context_snapshot"]["context_window"]
    assert window["limit"] == 8
    assert window["retained"] == 8
    assert window["omitted_turns"] == 2
    assert window["summary"] == "2 earlier turns omitted. 8 recent turns retained."
    assert "Paris" not in window["summary"]
    ctx = app.state.vayu.orchestrator.session_context["owner:window"]
    assert len(ctx["turns"]) == 8
    assert ctx["turns"][0]["text"] == "calculate 2 + 1"
    assert str(ctx["last_calc_result"]) == "10"
    follow = owner.post(
        "/commands",
        json={"text": "add 2 to that", "mode": "ask", "session_id": "window"},
    ).json()
    assert "12" in follow["summary"]
    other_session = owner.post(
        "/commands",
        json={"text": "add 2 to that", "mode": "ask", "session_id": "other"},
    ).json()
    assert "12" not in other_session["summary"]
    other_account = user.post(
        "/commands",
        json={"text": "calculate 1 + 1", "mode": "ask", "session_id": "window"},
    ).json()
    assert other_account["context_snapshot"]["context_window"]["omitted_turns"] == 0
    assert "owner:window" in app.state.vayu.orchestrator.session_context
    assert app.state.vayu.orchestrator.session_context["user_b:window"]["turns"][0]["text"] == "calculate 1 + 1"

    restarted = TestClient(create_app(cfg))
    token = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    restarted.headers["Authorization"] = f"Bearer {token}"
    again = restarted.post(
        "/commands",
        json={"text": "calculate 4 + 1", "mode": "ask", "session_id": "window"},
    ).json()
    assert again["context_snapshot"]["context_window"]["retained"] == 8
    assert again["context_snapshot"]["context_window"]["omitted_turns"] >= 2


def test_cancelled_progress_writes_nothing(world):
    cfg, app, owner, _user = world
    owner.patch("/permissions/files.sandbox", json={"granted": True})
    before = owner.get("/notes").json()

    def stop_before_execute(message: str) -> bool:
        return message != "Executing"

    task = app.state.vayu.orchestrator.submit_command(
        text="Write note should-not-exist",
        mode=AgentMode.AGENT,
        account_id="owner",
        progress=stop_before_execute,
    )
    assert task.status.value == "cancelled"
    assert "Nothing ran" in task.summary or "cancelled" in task.summary.lower()
    assert owner.get("/notes").json() == before
    assert list(Path(cfg.data_dir).rglob("*.md")) == []


def test_closing_the_command_stream_cancels_before_the_write(world):
    cfg, app, owner, _user = world
    owner.patch("/permissions/files.sandbox", json={"granted": True})
    original = app.state.vayu.orchestrator.submit_command
    entered = threading.Event()
    closed = threading.Event()

    def delayed(**kwargs):
        progress = kwargs.get("progress")

        def wrapped(message: str) -> bool:
            ok = True if progress is None else bool(progress(message))
            if message == "Thinking":
                entered.set()
                closed.wait(2)
            return ok

        kwargs["progress"] = wrapped
        return original(**kwargs)

    app.state.vayu.orchestrator.submit_command = delayed
    lines: list[str] = []

    def reader() -> None:
        with owner.stream(
            "POST",
            "/commands/stream",
            json={"text": "Write note stream-cancel", "mode": "agent"},
        ) as response:
            for line in response.iter_lines():
                lines.append(line)
                break
        closed.set()

    worker = threading.Thread(target=reader)
    worker.start()
    assert entered.wait(2)
    worker.join(3)
    time.sleep(0.4)
    assert len(lines) == 1
    first = json.loads(lines[0])
    assert first["phase"] == "Thinking"
    assert first["seq"] == 1
    assert first["stream_id"]
    assert owner.get("/notes").json() == []
    tasks = owner.get("/tasks").json()
    assert tasks[-1]["status"] == "cancelled"
    assert "cancelled" in tasks[-1]["summary"].lower()
    assert list(Path(cfg.data_dir).rglob("*.md")) == []
