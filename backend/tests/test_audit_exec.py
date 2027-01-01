"""Dependency, bundle, patch, redaction, license, and triage checks."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "N" * 36
TOKEN = "sk-provider-error-fixture-280"
FIXTURE = "sk-vault-fixture-attachment-19"
PATTERN = re.compile(
    r"(sk-[A-Za-z0-9_\-]{8,}|sk_live_[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]{8,}|"
    r"AIza[A-Za-z0-9_\-]{10,}|AKIA[0-9A-Z]{16})"
)


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def test_exec277_lockfile_pins_every_backend_dependency():
    lines = [
        line.strip()
        for line in (ROOT / "backend" / "requirements.lock").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    assert lines
    assert all("==" in line for line in lines)
    evidence = (ROOT / "docs" / "parallel" / "dependency-audit.md").read_text(encoding="utf-8")
    assert "pip-audit" in evidence
    assert "No known vulnerabilities found" in evidence
    assert "2027-01-01T" in evidence


def test_exec278_desktop_bundle_has_no_credential_values():
    roots = [ROOT / "desktop" / "src"]
    dist = ROOT / "desktop" / "dist"
    if dist.is_dir():
        roots.append(dist)
    hits = []
    scanned = 0
    for root in roots:
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() in {".png", ".jpg", ".ico", ".woff", ".woff2"}:
                continue
            scanned += 1
            text = path.read_text(encoding="utf-8", errors="ignore")
            if PATTERN.search(text):
                hits.append(str(path.relative_to(ROOT)))
    assert scanned > 0
    assert hits == []
    if dist.is_dir():
        assert (dist / "index.html").is_file()


def test_exec279_prepublish_scan_flags_fake_key_before_commit(tmp_path: Path):
    diff = tmp_path / "patch.diff"
    diff.write_text("+api_key = 'sk-prepublish-fixture-2790'\n", encoding="utf-8")
    flagged = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "prepublish_scan.py"), "--diff", str(diff)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert flagged.returncode == 1
    assert "flagged" in flagged.stdout
    assert "sk-prepublish-fixture-2790" not in flagged.stdout
    clean = tmp_path / "clean.diff"
    clean.write_text("+print('hello')\n", encoding="utf-8")
    accepted = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "prepublish_scan.py"), "--diff", str(clean)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert accepted.returncode == 0


def test_exec280_provider_error_token_is_removed_from_diagnostics(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    result = client.post(
        "/answer/assist",
        json={
            "task": "troubleshoot",
            "prompt": "diagnose",
            "error_text": f"HTTP 401 unauthorized token {TOKEN}",
        },
    )
    assert result.status_code == 200, result.text
    assert TOKEN not in result.text
    diagnostics = client.get("/diagnostics")
    assert diagnostics.status_code == 200
    assert TOKEN not in diagnostics.text
    assert "[REDACTED_KEY]" in diagnostics.json()["last_provider_error"]
    audit = client.get("/audit").text
    assert TOKEN not in audit
    log_path = Path(client.app.state.vayu.config.audit_log_path)
    assert TOKEN not in log_path.read_text(encoding="utf-8")


def test_exec281_license_inventory_retains_required_notices(tmp_path: Path):
    out = tmp_path / "licenses.md"
    ran = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "license_inventory.py"), "--out", str(out)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert ran.returncode == 0, ran.stderr
    text = out.read_text(encoding="utf-8")
    assert "fastapi" in text
    assert "MIT" in text
    assert "Product LICENSE file present: no" in text
    assert "cryptography" in text


def test_exec282_synthetic_fixture_is_triaged_without_a_real_key():
    triage = (ROOT / "docs" / "parallel" / "dependency-audit.md").read_text(encoding="utf-8")
    assert FIXTURE in triage
    assert "non-secret test fixture" in triage
    assert "sk-live-" not in triage
    flagged = PATTERN.search(FIXTURE)
    assert flagged is not None
