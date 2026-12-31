"""Capability table keeps available, unavailable, and permission-required states."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Z" * 36


def test_capability_table_keeps_distinct_states(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    client = TestClient(app)
    client.headers["Authorization"] = (
        "Bearer " + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    caps = client.get("/capabilities").json()
    modes = {item["id"]: item["status"] for item in caps["modes"]}
    assert modes["ask"] == "available"
    tools = {item["id"]: item for item in caps["tools"]}
    assert tools["files.sandbox"]["status"] == "permission_required"
    assert tools["files.sandbox"]["granted"] is False
    assert tools["desktop.control"]["status"] == "unavailable"
    statuses = {item["status"] for item in caps["tools"]}
    assert {"permission_required", "unavailable"} <= statuses
    client.patch("/permissions/files.sandbox", json={"granted": True})
    granted = client.get("/capabilities").json()
    sandbox = next(item for item in granted["tools"] if item["id"] == "files.sandbox")
    assert sandbox["granted"] is True
    assert sandbox["status"] == "permission_required"
