"""Owner bootstrap, reauthentication, and credential lifecycle acceptance checks."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.vault import OwnerCredentialVault

OWNER_KEY = "A" * 36
SECRET = "sk-accept-lifecycle-5500"


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    client = TestClient(app)
    return cfg, app, client


def _pair(client: TestClient) -> None:
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_at103_public_registration_cannot_assign_owner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    denied = client.post("/auth/register", json={"role": "owner", "is_owner": True})
    assert denied.status_code == 403
    assert denied.json()["detail"] == "public_owner_bootstrap_forbidden"
    audit = next(
        event
        for event in app.state.auth_failures
        if event["event"] == "public_owner_bootstrap_attempt"
    )
    assert audit["principal_id"] == "anonymous"
    assert OWNER_KEY not in str(audit)
    _pair(client)
    me = client.get("/session/me").json()
    assert me["role"] == "owner"
    assert me["account_id"] == "owner"


def test_at104_stale_reauth_blocks_credential_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    _pair(client)
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "replace", "secret_value": SECRET},
    ).json()
    fresh = client.get("/session/me").json()
    assert fresh["reauth_fresh"] is True
    assert fresh["reauth_expires_in"] > 0
    app.state.expire_reauth(client.headers["Authorization"])
    stale = client.get("/session/me").json()
    assert stale["reauth_fresh"] is False
    assert stale["reauth_expires_in"] == 0
    blocked = client.put(
        f"/owner/credentials/{added['credential_id']}",
        json={"new_secret_value": "sk-accept-lifecycle-6600", "expected_version": added["version"]},
    )
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "reauth_required"
    current = client.get(f"/owner/credentials/{added['credential_id']}").json()
    assert current["version"] == added["version"]
    assert current["masked_hint"] == "****5500"
    assert current["rotation_pending"] is False
    audit = client.get("/owner/audit").json()
    assert any(event["event"] == "reauth_required" for event in audit["auth_failures"])
    assert SECRET not in str(audit)
    renewed = client.post("/owner/reauth", json={"pairing_key": OWNER_KEY})
    assert renewed.status_code == 200
    assert renewed.json()["reauth_fresh"] is True
    replaced = client.put(
        f"/owner/credentials/{added['credential_id']}",
        json={"new_secret_value": "sk-accept-lifecycle-6600", "expected_version": added["version"]},
    )
    assert replaced.status_code == 200
    assert replaced.json()["rotation_pending"] is True
    assert "sk-accept-lifecycle-6600" not in replaced.text


def test_at112_restart_keeps_metadata_without_raw_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    _pair(client)
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "persist", "secret_value": SECRET},
    )
    assert added.status_code == 200
    credential_id = added.json()["credential_id"]
    restarted = TestClient(create_app(cfg))
    _pair(restarted)
    detail = restarted.get(f"/owner/credentials/{credential_id}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["credential_id"] == credential_id
    assert body["has_secret"] is True
    assert body["masked_hint"] == "****5500"
    assert SECRET not in detail.text
    disk = b"".join(path.read_bytes() for path in tmp_path.rglob("*") if path.is_file())
    assert SECRET.encode() not in disk


def test_at113_at114_discovery_keeps_gaps_and_twenty_seven_keys(tmp_path: Path):
    vault = OwnerCredentialVault(tmp_path / "vault.enc", Fernet(Fernet.generate_key()))
    env = {
        "OPENAI_API_KEY": "sk-syn-base-0000-abcd",
        "OPENAI_API_KEY_1": "sk-syn-gap-0001-abcd",
        "OPENAI_API_KEY_3": "sk-syn-gap-0003-abcd",
        "OPENAI_API_KEY_4": "",
    }
    env.update({f"GEMINI_API_KEY_{i}": f"gm-syn-key-{i:04d}-abcd" for i in range(1, 28)})
    started = time.perf_counter()
    found = vault.discover_env_credentials(env, actor_role="owner")
    elapsed = time.perf_counter() - started
    assert found["discovered"] == 30
    assert found["skipped_empty"] == 1
    assert elapsed < 5
    listed = vault.list_metadata(actor_role="owner", limit=200)["items"]
    openai = [item for item in listed if item["provider"] == "openai"]
    assert [item["label"] for item in openai] == [
        "openai env base",
        "openai env #1",
        "openai env #3",
    ]
    gemini = [item for item in listed if item["provider"] == "gemini"]
    assert len(gemini) == 27
    assert len({item["credential_id"] for item in listed}) == 30
    assert "sk-syn-base-0000-abcd" not in str(listed)


def test_at116_at117_duplicate_and_invalid_secrets_are_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _cfg, _app_obj, client = _make(tmp_path, monkeypatch)
    _pair(client)
    first = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "one", "secret_value": SECRET},
    )
    assert first.status_code == 200
    duplicate = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "two", "secret_value": SECRET},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "duplicate_credential"
    assert SECRET not in duplicate.text
    empty = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "empty", "secret_value": ""},
    )
    malformed = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "bad", "secret_value": "short key"},
    )
    assert empty.status_code == 422
    assert malformed.status_code == 422
    listed = client.get("/owner/credentials").json()
    assert listed["total"] == 1
    disk = b"".join(path.read_bytes() for path in tmp_path.rglob("*") if path.is_file())
    assert SECRET.encode() not in disk
    assert b"short key" not in disk


def test_at118_at119_revoke_and_rotation_change_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    _pair(client)
    added = client.post(
        "/owner/credentials",
        json={
            "provider": "openai",
            "label": "active",
            "secret_value": SECRET,
            "models": ["gpt-4o-mini"],
        },
    ).json()
    enabled = client.patch("/owner/catalog/gpt-4o-mini", json={"enabled": True})
    assert enabled.status_code == 200
    selected = app.state.vayu.providers.select_model_for_task(preferred_model="gpt-4o-mini")
    assert selected["model_id"] == "gpt-4o-mini"
    rotated = client.put(
        f"/owner/credentials/{added['credential_id']}",
        json={
            "new_secret_value": "sk-accept-lifecycle-8800",
            "expected_version": added["version"],
            "overlap_seconds": 90,
        },
    ).json()
    assert rotated["credential_id"] == added["credential_id"]
    assert rotated["rotation_pending"] is True
    assert rotated["overlap_until"] is not None
    assert rotated["masked_hint"] == "****5500"
    promoted = client.post(
        f"/owner/credentials/{added['credential_id']}/test",
        json={"simulated_status": 200},
    ).json()
    assert promoted["status"] == "rotation_validated"
    detail = client.get(f"/owner/credentials/{added['credential_id']}").json()
    assert detail["rotation_pending"] is False
    assert detail["masked_hint"] == "****8800"
    current = client.get(f"/owner/credentials/{added['credential_id']}").json()
    revoked = client.patch(
        f"/owner/credentials/{added['credential_id']}/status",
        json={"status": "revoked", "expected_version": current["version"]},
    )
    assert revoked.status_code == 200
    with pytest.raises(ValueError, match="preferred_model_unavailable"):
        app.state.vayu.providers.select_model_for_task(preferred_model="gpt-4o-mini")
    retry = client.post(
        "/providers/retry",
        json={"preferred_model": "gpt-4o-mini", "simulated_status": 504, "expression": "2 + 2"},
    )
    assert retry.status_code == 422
    assert retry.json()["detail"] == "preferred_model_unavailable"
    status = next(
        row for row in client.get("/providers/status").json()["providers"] if row["id"] == "openai_compatible"
    )
    assert status["configured"] is False
    audit = client.get("/owner/audit").text
    assert "revok" in audit.lower()
    assert SECRET not in audit
    assert "sk-accept-lifecycle-8800" not in audit


def test_at120_concurrent_updates_keep_one_version(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _cfg, _app_obj, client = _make(tmp_path, monkeypatch)
    _pair(client)
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "race", "secret_value": SECRET},
    ).json()
    vault = client.app.state.vayu.vault

    def rotate(secret: str):
        try:
            return vault.rotate_credential(
                added["credential_id"],
                actor_role="owner",
                new_secret_value=secret,
                expected_version=added["version"],
            )
        except Exception as exc:  # noqa: BLE001 - the race records the conflict type
            return exc

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(rotate, "sk-accept-lifecycle-7100")
        second = pool.submit(rotate, "sk-accept-lifecycle-7200")
        results = [first.result(), second.result()]
    winners = [item for item in results if isinstance(item, dict)]
    conflicts = [item for item in results if isinstance(item, Exception)]
    assert len(winners) == 1
    assert len(conflicts) == 1
    assert str(conflicts[0]) == "version_conflict"
    final = client.get(f"/owner/credentials/{added['credential_id']}").json()
    assert final["version"] == winners[0]["version"]
    assert final["rotation_pending"] is True
    assert SECRET not in str(final)
    stale = client.put(
        f"/owner/credentials/{added['credential_id']}",
        json={"new_secret_value": "sk-accept-lifecycle-7300", "expected_version": added["version"]},
    )
    assert stale.status_code == 409
    assert stale.json()["detail"] == "version_conflict"
