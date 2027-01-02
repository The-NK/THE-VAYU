"""Provider context stays within relevant turns and the documented model limit."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "P" * 36
USER_KEY = "Q" * 36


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
    return app, owner, user


def test_context_window_uses_relevant_turns_and_documented_model_limit(world):
    app, owner, user = world
    models = {row["model_id"]: row for row in owner.get("/models").json()}
    local = models["vayu-local-rules-v1"]
    assert local["max_context_tokens"] == 16384
    assert local["metadata_source"] == "local_runtime"

    last = None
    for index in range(3):
        last = owner.post(
            "/commands",
            json={"text": f"calculate {index} + 1", "mode": "ask", "session_id": "bound"},
        ).json()
    window = last["context_snapshot"]["context_window"]
    assert window["model_id"] == "vayu-local-rules-v1"
    assert window["max_context_tokens"] == 16384
    assert window["metadata_source"] == "local_runtime"
    assert window["retained"] == 3
    assert window["limited_by"] == "relevance"
    assert window["assembled_chars"] <= window["capability_bound_chars"]

    app.state.vayu.providers.catalog["vayu-local-rules-v1"].max_context_tokens = 20
    bounded = None
    for index in range(6):
        bounded = owner.post(
            "/commands",
            json={
                "text": f"calculate {index} + 2 with a short note",
                "mode": "ask",
                "session_id": "tight",
            },
        ).json()
    tight = bounded["context_snapshot"]["context_window"]
    assert tight["max_context_tokens"] == 20
    assert tight["capability_bound_chars"] == 80
    assert tight["limited_by"] == "model_capability"
    assert tight["retained"] < 6
    assert tight["assembled_chars"] <= 80
    turns = app.state.vayu.orchestrator.session_context["owner:tight"]["turns"]
    assert turns[-1]["text"] == "calculate 5 + 2 with a short note"
    assert all("Paris" not in item["text"] for item in turns)

    other = owner.post(
        "/commands",
        json={"text": "calculate 9 + 1", "mode": "ask", "session_id": "fresh"},
    ).json()
    assert other["context_snapshot"]["context_window"]["retained"] == 1
    foreign = user.post(
        "/commands",
        json={"text": "calculate 1 + 1", "mode": "ask", "session_id": "tight"},
    ).json()
    assert foreign["context_snapshot"]["context_window"]["retained"] == 1
    assert app.state.vayu.orchestrator.session_context["owner:tight"]["turns"][-1]["text"].endswith(
        "short note"
    )
