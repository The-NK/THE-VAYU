"""Owner vault reauth, duplicate, discovery, conflict, and export checks."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.vault import OwnerCredentialVault

OWNER_KEY = "S" * 36
SECRET = "sk-vault-exec-7700"


def _client(tmp_path: Path, monkeypatch) -> tuple[object, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return app, client


def test_exec020_stale_reauth_blocks_credential_delete(tmp_path, monkeypatch):
    app, client = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "revoke-me", "secret_value": SECRET},
    ).json()
    app.state.expire_reauth(client.headers["Authorization"])
    blocked = client.delete(f"/owner/credentials/{added['credential_id']}")
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "reauth_required"
    kept = client.get(f"/owner/credentials/{added['credential_id']}")
    assert kept.status_code == 200
    audit = client.get("/owner/audit").json()
    assert any(event["event"] == "reauth_required" for event in audit["auth_failures"])
    assert SECRET not in str(audit)


def test_exec021_duplicate_key_is_rejected_without_the_raw_value(tmp_path, monkeypatch):
    _, client = _client(tmp_path, monkeypatch)
    first = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "one", "secret_value": SECRET},
    )
    assert first.status_code == 200, first.text
    duplicate = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "two", "secret_value": SECRET},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "duplicate_credential"
    assert SECRET not in duplicate.text
    listed = client.get("/owner/credentials").json()
    assert SECRET not in str(listed)


def test_exec022_numbered_gaps_are_discovered_in_order(tmp_path):
    vault = OwnerCredentialVault(tmp_path / "vault.enc", Fernet(Fernet.generate_key()))
    env = {
        "OPENAI_API_KEY_1": "sk-syn-gap-0001-abcd",
        "OPENAI_API_KEY_5": "sk-syn-gap-0005-abcd",
        "OPENAI_API_KEY_27": "sk-syn-gap-0027-abcd",
        "OPENAI_API_KEY_9": "",
    }
    found = vault.discover_env_credentials(env, actor_role="owner")
    assert found["discovered"] == 3
    assert found["skipped_empty"] == 1
    listed = vault.list_metadata(actor_role="owner", limit=20)["items"]
    assert [item["label"] for item in listed] == [
        "openai env #1",
        "openai env #5",
        "openai env #27",
    ]
    rendered = str(found) + str(listed)
    assert "sk-syn-gap-0001-abcd" not in rendered
    assert "sk-syn-gap-0027-abcd" not in rendered


def test_exec023_stale_version_does_not_overwrite_the_newer_status(tmp_path, monkeypatch):
    _, client = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "race", "secret_value": SECRET},
    ).json()
    first = client.patch(
        f"/owner/credentials/{added['credential_id']}/status",
        json={"status": "disabled", "expected_version": added["version"]},
    )
    assert first.status_code == 200, first.text
    stale = client.patch(
        f"/owner/credentials/{added['credential_id']}/status",
        json={"status": "enabled", "expected_version": added["version"]},
    )
    assert stale.status_code == 409
    current = client.get(f"/owner/credentials/{added['credential_id']}").json()
    assert current["status"] == "disabled"
    assert current["version"] == first.json()["version"]


def test_exec024_backup_and_list_omit_the_plaintext_key(tmp_path, monkeypatch):
    _, client = _client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "export", "secret_value": SECRET},
    )
    assert added.status_code == 200, added.text
    listed = client.get("/owner/credentials")
    backup = client.get("/owner/credentials/backup")
    assert listed.status_code == 200
    assert backup.status_code == 200
    assert SECRET not in listed.text
    assert SECRET not in backup.text
    disk = b"".join(path.read_bytes() for path in (tmp_path / "data").rglob("*") if path.is_file())
    assert SECRET.encode() not in disk
