"""Skill manifests keep schemas, verification and registration bounds."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.skills.registry import SkillRegistry, bind_dispatch

OWNER_KEY = "K" * 36
USER_KEY = "U" * 36


@pytest.fixture
def clients(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    owner = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user = TestClient(app)
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )
    return owner, user


def test_registered_skills_share_manifest_and_permission_fields(clients):
    owner, _user = clients
    skills = owner.get("/skills").json()
    assert skills
    classes = {row["side_effect_class"] for row in skills}
    assert {"read", "draft", "write", "destructive"} <= classes
    ids = [row["skill_id"] for row in skills]
    assert len(ids) == len(set(ids))
    for row in skills:
        assert row["version"] == "1.0"
        assert row["purpose"]
        assert row["platforms"]
        assert row["required_scopes"]
        assert row["authentication"] == "paired_session"
        assert row["authorization"] == "scope_and_account"
        assert "dependencies" in row
        assert "provider_capabilities" in row
        if row["side_effect_class"] in {"write", "destructive"}:
            assert row["requires_verification"] is True
        if row["available"] is False:
            assert row["unavailable_reason"]
    delete = next(row for row in skills if row["skill_id"] == "files.sandbox_delete")
    assert delete["side_effect_class"] == "destructive"
    plan = next(row for row in skills if row["skill_id"] == "assistant.plan")
    assert plan["side_effect_class"] == "draft"


def test_manifest_validation_rejects_bad_version_scope_and_unsigned_code(clients):
    owner, user = clients
    base = {
        "skill_id": "reviewed.reader",
        "version": "1.0",
        "purpose": "Read a reviewed value",
        "side_effect_class": "read",
        "required_scopes": ["assistant:read"],
        "platforms": ["backend"],
    }
    bad_version = user.post("/skills/validate", json={**base, "version": "9.9"})
    bad_scope = user.post("/skills/validate", json={**base, "required_scopes": ["root:sudo"]})
    shell = user.post("/skills/validate", json={**base, "arbitrary_exec": True})
    assert bad_version.status_code == 422
    assert bad_version.json()["detail"] == "unsupported_manifest_version:9.9"
    assert bad_scope.status_code == 422
    assert "unrecognized_scope" in bad_scope.json()["detail"]
    assert shell.status_code == 422
    assert shell.json()["detail"] == "arbitrary_code_execution_forbidden"

    checked = user.post("/skills/validate", json={**base, "register": True})
    assert checked.status_code == 200
    assert checked.json()["registered"] is False
    assert checked.json()["skill"]["requires_verification"] is False
    listed = user.get("/skills").json()
    assert all(row["skill_id"] != "reviewed.reader" for row in listed)

    write = user.post(
        "/skills/validate",
        json={
            **base,
            "skill_id": "reviewed.writer",
            "side_effect_class": "write",
            "required_scopes": ["files.sandbox:write"],
            "requires_verification": False,
        },
    )
    assert write.status_code == 200
    assert write.json()["skill"]["requires_verification"] is True

    registered = owner.post("/skills/validate", json={**base, "register": True})
    assert registered.status_code == 200
    assert registered.json()["registered"] is True
    assert any(row["skill_id"] == "reviewed.reader" for row in owner.get("/skills").json())


def test_dispatch_uses_registered_skill_names_only():
    known = bind_dispatch("calculate", {"expression": "2 + 2"})
    unknown = bind_dispatch("guessed.api", {})
    deleted = bind_dispatch("delete_file", {"path": "notes/draft.md"})
    assert known["skill_id"] == "math.calculator"
    assert known["schema_ok"] is True
    assert unknown["skill_id"] is None
    assert unknown["skill_available"] is False
    assert deleted["skill_id"] == "files.sandbox_delete"
    registry = SkillRegistry()
    assert registry.get("guessed.api") is None
    assert registry.get("math.calculator") is not None
