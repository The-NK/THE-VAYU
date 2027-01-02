"""AX-21.4 diagnostic and audit exports omit seeded private markers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "O" * 36
PROMPT = "PROMPT-MARKER-AX214"
PATH_MARKER = "PATH-MARKER-AX214"
SECRET = "sk-PROVIDER-MARKER-AX214-abcdef"


def test_diagnostics_and_audit_omit_seeded_markers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(
        env="development",
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
    )
    app = create_app(cfg)
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    client.post("/commands", headers=headers, json={"text": PROMPT, "mode": "ask"})
    client.post(
        "/memory/preferences",
        headers=headers,
        json={"key": "path", "value": f"C:/secret/{PATH_MARKER}.txt"},
    )
    app.state.vayu.vault.discover_env_credentials({"OPENAI_API_KEY": SECRET})
    app.state.vayu.providers.sync_configured_from_vault(app.state.vayu.vault)

    diag = client.get("/diagnostics", headers=headers)
    audit = client.get("/audit", headers=headers)
    blob = json.dumps({"diagnostics": diag.json(), "audit": audit.json()})
    assert diag.status_code == 200
    assert PROMPT not in blob
    assert PATH_MARKER not in blob
    assert SECRET not in blob
    assert diag.json()["secrets_exposed"] is False
    log_text = cfg.audit_log_path.read_text(encoding="utf-8") if cfg.audit_log_path.exists() else ""
    assert PROMPT not in log_text
    assert PATH_MARKER not in log_text
    assert SECRET not in log_text
