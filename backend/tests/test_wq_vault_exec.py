"""Owner vault lifecycle, preview, wrong-key restart, and non-owner denial."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from cryptography.fernet import Fernet, InvalidToken
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "B" * 36
USER_KEY = "C" * 36
SECRET = "sk-synthetic-vault-wq-aaaa"
ROTATED = "sk-synthetic-vault-wq-bbbb"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _client(tmp_path: Path, monkeypatch, key: str | None = None):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    data = tmp_path / "data"
    cfg = VayuConfig(
        data_dir=data,
        encryption_key=key or Fernet.generate_key().decode("ascii"),
    )
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    other = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    }
    return cfg, data, client, owner, other


def test_wq337_owner_can_add_mask_disable_rotate_and_revoke(tmp_path, monkeypatch):
    cfg, data, client, owner, _other = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "lifecycle", "secret_value": SECRET},
    )
    assert added.status_code == 200, added.text
    body = added.json()
    assert body["masked_hint"] == "****aaaa"
    assert body["status"] == "enabled"
    assert SECRET not in added.text
    vault = data / "owner_credentials.enc"
    assert vault.exists()
    assert SECRET.encode() not in vault.read_bytes()
    credential_id = body["credential_id"]

    disabled = client.patch(
        f"/owner/credentials/{credential_id}/status",
        headers=owner,
        json={"status": "disabled", "expected_version": body["version"]},
    )
    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["status"] == "disabled"
    assert SECRET not in disabled.text

    enabled = client.patch(
        f"/owner/credentials/{credential_id}/status",
        headers=owner,
        json={"status": "enabled", "expected_version": disabled.json()["version"]},
    )
    assert enabled.status_code == 200, enabled.text
    rotated = client.put(
        f"/owner/credentials/{credential_id}",
        headers=owner,
        json={"new_secret_value": ROTATED, "expected_version": enabled.json()["version"]},
    )
    assert rotated.status_code == 200, rotated.text
    assert rotated.json()["rotation_pending"] is True
    assert rotated.json()["masked_hint"] == "****aaaa"
    assert ROTATED not in rotated.text
    promoted = client.post(
        f"/owner/credentials/{credential_id}/test",
        headers=owner,
        json={"simulated_status": 200},
    )
    assert promoted.status_code == 200, promoted.text
    detail = client.get(f"/owner/credentials/{credential_id}", headers=owner).json()
    assert detail["rotation_pending"] is False
    assert detail["masked_hint"] == "****bbbb"
    assert ROTATED not in str(detail)

    revoked = client.patch(
        f"/owner/credentials/{credential_id}/status",
        headers=owner,
        json={"status": "revoked", "expected_version": detail["version"]},
    )
    assert revoked.status_code == 200, revoked.text
    assert revoked.json()["status"] == "revoked"
    assert revoked.json()["masked_hint"] == "revoked"
    assert SECRET not in revoked.text
    assert ROTATED not in revoked.text

    restarted = TestClient(create_app(cfg))
    token = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    listed = restarted.get("/owner/credentials", headers={"Authorization": f"Bearer {token}"})
    assert listed.status_code == 200, listed.text
    assert SECRET not in listed.text
    assert ROTATED not in listed.text
    kept = next(item for item in listed.json()["items"] if item["credential_id"] == credential_id)
    assert kept["status"] == "revoked"
    assert kept["masked_hint"] == "revoked"


def test_wq341_wq342_cancel_pending_rotation_keeps_the_prior_credential(tmp_path, monkeypatch):
    cfg, _data, client, owner, other = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "pending", "secret_value": SECRET},
    ).json()
    credential_id = added["credential_id"]
    rotated = client.put(
        f"/owner/credentials/{credential_id}",
        headers=owner,
        json={"new_secret_value": ROTATED, "expected_version": added["version"]},
    )
    assert rotated.status_code == 200, rotated.text
    assert rotated.json()["rotation_pending"] is True
    denied = client.post(
        f"/owner/credentials/{credential_id}/rotation/cancel",
        headers=other,
        json={"expected_version": rotated.json()["version"]},
    )
    assert denied.status_code == 403
    cancelled = client.post(
        f"/owner/credentials/{credential_id}/rotation/cancel",
        headers=owner,
        json={"expected_version": rotated.json()["version"]},
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["cancelled"] is True
    assert cancelled.json()["rotation_pending"] is False
    assert cancelled.json()["masked_hint"] == "****aaaa"
    assert cancelled.json()["version"] == rotated.json()["version"] + 1
    assert SECRET not in cancelled.text
    assert ROTATED not in cancelled.text
    checked = client.post(
        f"/owner/credentials/{credential_id}/test",
        headers=owner,
        json={"simulated_status": 200},
    )
    assert checked.status_code == 200, checked.text
    detail = client.get(f"/owner/credentials/{credential_id}", headers=owner).json()
    assert detail["rotation_pending"] is False
    assert detail["masked_hint"] == "****aaaa"
    restarted = TestClient(create_app(cfg))
    token = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    kept = restarted.get(f"/owner/credentials/{credential_id}", headers=headers).json()
    assert kept["rotation_pending"] is False
    assert kept["masked_hint"] == "****aaaa"
    assert kept["version"] == detail["version"]
    assert SECRET not in str(kept)
    assert ROTATED not in str(kept)
    assert kept["status"] == "enabled"


def test_wq338_impact_preview_does_not_change_the_credential(tmp_path, monkeypatch):
    _cfg, _data, client, owner, _other = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "preview", "secret_value": SECRET},
    ).json()
    preview = client.get(f"/owner/credentials/{added['credential_id']}/impact", headers=owner)
    assert preview.status_code == 200, preview.text
    assert SECRET not in preview.text
    assert preview.json()["credential_id"] == added["credential_id"]
    current = client.get(f"/owner/credentials/{added['credential_id']}", headers=owner).json()
    assert current["status"] == "enabled"
    assert current["version"] == added["version"]
    assert current["masked_hint"] == "****aaaa"


def test_wq339_wrong_key_restart_leaves_the_vault_file_unchanged(tmp_path, monkeypatch):
    cfg, data, client, owner, _other = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "kept", "secret_value": SECRET},
    )
    assert added.status_code == 200, added.text
    vault = data / "owner_credentials.enc"
    before = _digest(vault)
    wrong = VayuConfig(data_dir=data, encryption_key=Fernet.generate_key().decode("ascii"))
    with pytest.raises(InvalidToken):
        create_app(wrong)
    assert _digest(vault) == before
    restored = TestClient(create_app(cfg))
    token = restored.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    listed = restored.get("/owner/credentials", headers={"Authorization": f"Bearer {token}"})
    assert listed.status_code == 200, listed.text
    assert SECRET not in listed.text
    kept = next(
        item for item in listed.json()["items"] if item["credential_id"] == added.json()["credential_id"]
    )
    assert kept["status"] == "enabled"
    assert kept["masked_hint"] == "****aaaa"


def test_wq340_non_owner_cannot_list_write_or_rotate(tmp_path, monkeypatch):
    _cfg, data, client, owner, other = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "owner-only", "secret_value": SECRET},
    ).json()
    before = _digest(data / "owner_credentials.enc")
    listed = client.get("/owner/credentials", headers=other)
    written = client.post(
        "/owner/credentials",
        headers=other,
        json={"provider": "openai", "label": "blocked", "secret_value": "sk-synthetic-vault-wq-cccc"},
    )
    rotated = client.put(
        f"/owner/credentials/{added['credential_id']}",
        headers=other,
        json={"new_secret_value": ROTATED, "expected_version": added["version"]},
    )
    assert listed.status_code == 403
    assert written.status_code == 403
    assert rotated.status_code == 403
    assert SECRET not in listed.text
    assert SECRET not in written.text
    assert ROTATED not in rotated.text
    assert _digest(data / "owner_credentials.enc") == before
    current = client.get(f"/owner/credentials/{added['credential_id']}", headers=owner).json()
    assert current["status"] == "enabled"
    assert current["masked_hint"] == "****aaaa"


def test_wq343_correct_key_still_lists_the_credential_after_a_wrong_key(tmp_path, monkeypatch):
    cfg, data, client, owner, _other = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "repeat", "secret_value": SECRET},
    ).json()
    vault = data / "owner_credentials.enc"
    before = _digest(vault)
    with pytest.raises(InvalidToken):
        create_app(VayuConfig(data_dir=data, encryption_key=Fernet.generate_key().decode("ascii")))
    assert _digest(vault) == before
    restored = TestClient(create_app(cfg))
    token = restored.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    disabled = restored.patch(
        f"/owner/credentials/{added['credential_id']}/status",
        headers=headers,
        json={"status": "disabled", "expected_version": added["version"]},
    )
    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["status"] == "disabled"
    assert SECRET not in disabled.text
    assert disabled.json()["masked_hint"] == "****aaaa"
