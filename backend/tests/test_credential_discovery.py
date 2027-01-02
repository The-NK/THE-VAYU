"""Owner credential discovery, recovery bounds and vault service authorization."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.vault import BACKUP_RECORD_LIMIT, OwnerCredentialVault, VaultError

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "O" * 36
USER_KEY = "U" * 36
SECRET = "sk-synthetic-discovery-aaaa"


def _pair(client: TestClient, key: str) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_credential_discovery_recovery_and_service_denial(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    guide = (ROOT / "docs/parallel/secret-setup.md").read_text(encoding="utf-8")
    settings = (ROOT / "desktop/src/settings.ts").read_text(encoding="utf-8")
    assert "OPENAI_API_KEY_1" in guide
    assert "backup_too_large" in guide
    assert "no unauthenticated recovery route" in guide
    assert "secret_value" not in settings
    assert "apiKey" not in settings
    assert "api_key" not in settings

    vault = OwnerCredentialVault(tmp_path / "vault.enc", Fernet(Fernet.generate_key()))
    with pytest.raises(PermissionError):
        vault.add_credential(
            actor_role="user",
            provider="openai",
            label="nope",
            secret_value=SECRET,
        )
    env = {
        "OPENAI_API_KEY": SECRET,
        "OPENAI_API_KEY_1": "sk-synthetic-gap-0001",
        "OPENAI_API_KEY_3": "sk-synthetic-gap-0003",
        "OPENAI_API_KEY_4": "",
        "OPENAI_API_KEY_5": "bad",
        "OPENAI_API_KEY_6": SECRET,
        "GEMINI_API_KEY_2": "gm-synthetic-other-provider",
    }
    env.update({f"NVIDIA_API_KEY_{i}": f"nv-synthetic-key-{i:04d}-zz" for i in range(1, 36)})
    started = time.perf_counter()
    found = vault.discover_env_credentials(env, actor_role="owner")
    elapsed = time.perf_counter() - started
    assert found["discovered"] == 39
    assert found["skipped_empty"] == 1
    assert found["skipped_malformed"] == 1
    assert found["duplicates"] == 1
    assert elapsed < 5
    again = vault.discover_env_credentials(env, actor_role="owner")
    assert again["discovered"] == 0
    assert again["duplicates"] == 40
    page = vault.list_metadata(actor_role="owner", offset=0, limit=20)
    assert page["total"] == 39
    assert page["has_more"] is True
    assert len(page["items"]) == 20
    blob = str(page)
    assert SECRET not in blob
    assert "dedup_tag" not in blob
    sources = [item["label"] for item in vault.list_metadata(actor_role="owner", limit=200)["items"] if item["provider"] == "openai"]
    assert sources[0].endswith("base")
    assert any(label.endswith("#1") for label in sources)
    assert any(label.endswith("#3") for label in sources)
    assert not any(label.endswith("#2") for label in sources)

    oversized = {
        "schema_version": 1,
        "records": [{"credential_id": f"crd_{i}", "provider": "openai"} for i in range(BACKUP_RECORD_LIMIT + 1)],
    }
    with pytest.raises(VaultError, match="backup_too_large"):
        vault.restore_metadata_backup(oversized, actor_role="owner")

    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    cfg = VayuConfig(
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        cors_origins=("http://tauri.localhost",),
    )
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    _pair(owner, OWNER_KEY)
    _pair(user, USER_KEY)
    assert user.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "nope", "secret_value": SECRET, "models": []},
    ).status_code == 403
    denied_origin = owner.post(
        "/owner/credentials",
        headers={"Origin": "https://evil.example"},
        json={"provider": "openai", "label": "cross", "secret_value": SECRET, "models": []},
    )
    assert denied_origin.status_code == 403
    assert denied_origin.json()["detail"] == "origin_denied"
    cookie_only = TestClient(app).post(
        "/owner/credentials",
        headers={"Cookie": "session=owner"},
        json={"provider": "openai", "label": "cookie", "secret_value": SECRET, "models": []},
    )
    assert cookie_only.status_code == 401
    assert TestClient(app).post("/auth/recover").status_code in {401, 403, 404, 405}
    assert TestClient(app).post("/pair").status_code == 401

    created = owner.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "lab", "secret_value": SECRET, "models": []},
    ).json()
    assert SECRET not in str(created)
    rotated = owner.put(
        f"/owner/credentials/{created['credential_id']}",
        json={"new_secret_value": "sk-synthetic-replacement-bbbb", "expected_version": created["version"]},
    )
    assert rotated.status_code == 200
    assert "sk-synthetic-replacement-bbbb" not in rotated.text
    failed = owner.post(
        f"/owner/credentials/{created['credential_id']}/test",
        json={"simulated_status": 401},
    ).json()
    assert failed["status"] == "rotation_rejected"
    kept = owner.get("/owner/credentials").json()["items"][0]
    assert kept["masked_hint"].endswith("aaaa")
    backup = owner.get("/owner/credentials/backup").json()
    assert backup["contains_secrets"] is False
    assert SECRET not in str(backup)
    deleted = owner.delete(f"/owner/credentials/{created['credential_id']}")
    assert deleted.status_code == 200
    restored = owner.post("/owner/credentials/restore", json=backup).json()
    assert restored["reentry_required"] is True
    after = owner.get("/owner/credentials").json()["items"][0]
    assert after["reentry_required"] is True
    assert after["has_secret"] is False
    assert SECRET not in str(after)
    huge = owner.post(
        "/owner/credentials/restore",
        json={
            "schema_version": 1,
            "records": [{"credential_id": f"crd_{i}", "provider": "openai"} for i in range(BACKUP_RECORD_LIMIT + 1)],
        },
    )
    assert huge.status_code == 422
    assert huge.json()["detail"] == "backup_too_large"
