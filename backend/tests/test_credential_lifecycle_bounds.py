"""Credential overlap, persistence acknowledgement, concurrency and uncertain revoke."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
SECRET = "sk-synthetic-lifecycle-aaaa"


def _pair(client: TestClient) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_credential_overlap_persistence_and_uncertain_revoke(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    owner = TestClient(app)
    _pair(owner)

    plain = owner.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "plain", "secret_value": SECRET, "models": []},
    ).json()
    no_overlap = owner.put(
        f"/owner/credentials/{plain['credential_id']}",
        json={"new_secret_value": "sk-synthetic-lifecycle-bbbb", "expected_version": plain["version"]},
    ).json()
    assert no_overlap["overlap_until"] is None
    assert no_overlap["rotation_pending"] is True
    assert "sk-synthetic-lifecycle-bbbb" not in str(no_overlap)

    overlapped = owner.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "overlap", "secret_value": "gm-synthetic-lifecycle-cccc", "models": []},
    ).json()
    with_overlap = owner.put(
        f"/owner/credentials/{overlapped['credential_id']}",
        json={
            "new_secret_value": "gm-synthetic-lifecycle-dddd",
            "expected_version": overlapped["version"],
            "overlap_seconds": 120,
        },
    ).json()
    assert with_overlap["overlap_until"] is not None

    stale = owner.put(
        f"/owner/credentials/{plain['credential_id']}",
        json={"new_secret_value": "sk-synthetic-lifecycle-eeee", "expected_version": plain["version"]},
    )
    assert stale.status_code == 409
    assert stale.json()["detail"] == "version_conflict"
    current = owner.get("/owner/credentials").json()
    plain_now = next(item for item in current["items"] if item["credential_id"] == plain["credential_id"])
    assert plain_now["version"] == no_overlap["version"]

    vault = app.state.vayu.vault
    original_save = vault.save

    def fail_save() -> None:
        raise OSError("disk unavailable")

    vault.save = fail_save
    failed = owner.post(
        "/owner/credentials",
        json={"provider": "brave", "label": "fail", "secret_value": "br-synthetic-lifecycle-ffff", "models": []},
    )
    vault.save = original_save
    assert failed.status_code == 503
    assert failed.json()["detail"] == "storage_unavailable"
    listed = owner.get("/owner/credentials").json()
    assert listed["total"] == 2
    assert all(item["provider"] != "brave" for item in listed["items"])

    held = owner.post(
        "/owner/credentials",
        json={"provider": "tavily", "label": "held", "secret_value": "tv-synthetic-lifecycle-gggg", "models": []},
    ).json()
    vault.begin_authorized_use(held["credential_id"], actor_role="owner")
    revoked = owner.patch(
        f"/owner/credentials/{held['credential_id']}/status",
        json={"status": "revoked", "expected_version": held["version"]},
    )
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"
    vault.finish_authorized_use(held["credential_id"], actor_role="owner")
    again = owner.post(
        f"/owner/credentials/{held['credential_id']}/test",
        json={"simulated_status": 200},
    ).json()
    assert again["status"] == "uncertain_external_effect"
    assert again["retry_external_effect"] is False
    assert "tv-synthetic-lifecycle-gggg" not in str(again)
    second = owner.post(
        f"/owner/credentials/{held['credential_id']}/test",
        json={"simulated_status": 200},
    ).json()
    assert second["status"] == "uncertain_external_effect"
