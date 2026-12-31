"""Offline Render inspection, secret bounds and release evidence gates."""

from __future__ import annotations

import csv
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "R" * 36
USER_KEY = "S" * 36
SHA = re.compile(r"^[0-9a-f]{40}$")


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_render_blueprint_stays_preserved_and_undeployed():
    current = _read("render.yaml")
    baseline = subprocess.run(
        ["git", "-C", str(ROOT), "show", "caf5fb63cc7f546c77072e76631d86d7ad40d736:render.yaml"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert current == baseline
    assert "name: vayu-engine" in current
    assert "srit" not in current.lower()
    assert 'autoDeployTrigger: "off"' in current
    assert "healthCheckPath: /health" in current
    assert "sync: false" in current
    plan = _read("staging/PLAN.md")
    assert "awaiting owner approval" in plan.lower()
    assert "free Render blueprint lacks durable storage" in plan
    progress = _read("docs/parallel/intelligence-progress.md")
    assert "NOT READY" in progress
    assert "21d7558" in progress


def test_release_ledger_keeps_commit_environment_and_evidence_class():
    ledger = ROOT / "docs" / "parallel" / "intelligence-ledger.csv"
    with ledger.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2380
    evidenced = [row for row in rows if row["status"] in {"IMPLEMENTED_NOT_VERIFIED", "VERIFIED", "BLOCKED"}]
    assert evidenced
    for row in evidenced:
        assert SHA.match(row["tested_sha"])
        assert row["platform"] == "windows-server-2022-vm"
        assert row["evidence_class"] == "INTEGRATION"
        assert row["status"] != "VERIFIED" or row["evidence_class"] != "PHYSICAL"
    blocked = [row for row in rows if row["status"] == "BLOCKED"]
    assert blocked
    assert all(row["status"] != "VERIFIED" for row in blocked)
    verified = [row for row in rows if row["status"] == "VERIFIED"]
    assert all(row["evidence_class"] == "INTEGRATION" for row in verified)
    checklist = _read("docs/parallel/owner-actions.md")
    assert "Release stays NOT READY" in checklist
    assert "Agent C" in checklist
    published = []
    for folder in ("backend", "desktop/src", "desktop/src-tauri", "docs", "staging"):
        base = ROOT / folder
        if not base.exists():
            continue
        published.extend(base.rglob("*.exe"))
        published.extend(base.rglob("*.msi"))
        published.extend(base.rglob("*.apk"))
    assert published == []
    contract = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_contract.py")],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1125/1125" in contract.stdout
    assert "280/280" in contract.stdout


def test_local_health_auth_and_restart_stay_offline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=key)
    app = create_app(cfg)
    owner = TestClient(app)
    user = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    user.headers["Authorization"] = (
        "Bearer " + user.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    )

    cold_started = time.perf_counter()
    cold = owner.get("/health")
    cold_ms = (time.perf_counter() - cold_started) * 1000
    warm_started = time.perf_counter()
    warm = owner.get("/health")
    warm_ms = (time.perf_counter() - warm_started) * 1000
    assert cold.status_code == 200
    assert warm.status_code == 200
    assert cold_ms >= 0
    assert warm_ms >= 0

    denied = user.get("/owner/credentials")
    assert denied.status_code == 403
    body = owner.get("/providers/status").json()
    assert OWNER_KEY not in str(body)
    assert key not in str(body)

    granted = owner.patch("/permissions/files.sandbox", json={"granted": True})
    assert granted.status_code == 200
    assert owner.post("/notes", json={"title": "Gate", "content": "restart marker"}).status_code == 200
    restarted = TestClient(create_app(cfg))
    restarted.headers["Authorization"] = (
        "Bearer " + restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    assert [row["title"] for row in restarted.get("/notes").json()] == ["Gate"]

    evidence = "\n".join(
        path.read_text(encoding="utf-8", errors="ignore")
        for path in (
            ROOT / "docs" / "parallel" / "intelligence-progress.md",
            ROOT / "docs" / "parallel" / "intelligence-ledger.csv",
            ROOT / "docs" / "parallel" / "secret-setup.md",
            ROOT / "docs" / "parallel" / "owner-actions.md",
        )
    )
    assert OWNER_KEY not in evidence
    assert key not in evidence


def test_desktop_bundle_omits_server_secrets():
    dist = ROOT / "desktop" / "dist"
    if not dist.exists():
        pytest.skip("desktop bundle was not built")
    blob = "\n".join(path.read_text(encoding="utf-8", errors="ignore") for path in dist.rglob("*") if path.is_file())
    assert "VAYU_ENCRYPTION_KEY" not in blob
    assert "VAYU_PAIRING_KEY" not in blob
