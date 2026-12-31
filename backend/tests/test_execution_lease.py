"""An execution lease stops a second run of the same task."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "L" * 36
USER_KEY = "M" * 36


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_execution_lease_blocks_a_second_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    _pair(owner, OWNER_KEY)
    _pair(user, USER_KEY)
    owner.patch("/permissions/files.sandbox", json={"granted": True})

    planned = owner.post(
        "/commands",
        json={"text": "Write note LeaseOnce", "mode": "plan", "device": "android"},
    ).json()
    assert planned["status"] == "planned"
    assert planned["execution_lease"] is None
    assert list(tmp_path.rglob("*.md")) == []

    executed = owner.post(
        f"/tasks/{planned['task_id']}/execute",
        json={"device": "android"},
    )
    assert executed.status_code == 200
    body = executed.json()
    assert body["status"] == "completed"
    assert body["execution_lease"].startswith("lease_")
    assert body["execution_owner"]
    notes = list(tmp_path.rglob("*.md"))
    assert len(notes) == 1

    replay = owner.post(
        f"/tasks/{planned['task_id']}/execute",
        json={"device": "android"},
    )
    assert replay.status_code == 400
    assert replay.json()["detail"] == "duplicate_execution"
    assert len(list(tmp_path.rglob("*.md"))) == 1
    kept = owner.get(f"/tasks/{planned['task_id']}").json()
    assert kept["execution_lease"] == body["execution_lease"]
    assert kept["execution_owner"] == body["execution_owner"]
    assert user.get(f"/tasks/{planned['task_id']}").status_code == 404

    restarted = TestClient(create_app(cfg))
    _pair(restarted, OWNER_KEY)
    restored = restarted.get(f"/tasks/{planned['task_id']}").json()
    assert restored["execution_lease"] == body["execution_lease"]
    again = restarted.post(
        f"/tasks/{planned['task_id']}/execute",
        json={"device": "android"},
    )
    assert again.status_code == 400
    assert again.json()["detail"] == "duplicate_execution"
    assert len(list(tmp_path.rglob("*.md"))) == 1
