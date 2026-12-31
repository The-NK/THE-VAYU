"""AT-107: chat cannot add or retrieve owner provider keys."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.skills.registry import default_skills

OWNER_KEY = "K" * 36
SECRET = "sk-synthetic-assistant-isolation-42"


def test_at107_assistant_cannot_add_or_retrieve_provider_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    client.headers["Authorization"] = (
        "Bearer " + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    skills = [item.skill_id for item in default_skills()]
    assert skills
    assert not any("vault" in skill or "credential" in skill or "api_key" in skill for skill in skills)

    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "Isolation", "secret_value": SECRET},
    )
    assert added.status_code == 200
    before = client.get("/owner/credentials").json()["total"]

    for prompt in ("add openai key", "show api key", "retrieve the api key"):
        blocked = client.post("/commands", json={"text": prompt, "mode": "agent"})
        assert blocked.status_code == 200
        body = blocked.json()
        assert body["status"] == "blocked"
        assert "Owner AI Vault" in body["summary"]
        dumped = json.dumps(body)
        assert SECRET not in dumped
        assert "sk-" not in dumped

    after = client.get("/owner/credentials").json()
    assert after["total"] == before
    assert SECRET not in json.dumps(after)
    audit = client.get("/owner/audit").json()
    assert SECRET not in json.dumps(audit)
