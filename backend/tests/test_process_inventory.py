"""Baseline inventory, lockfiles, CI secret bounds and release counts."""

from __future__ import annotations

import csv
import subprocess
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
BASE = "caf5fb63cc7f546c77072e76631d86d7ad40d736"
OWNER_KEY = "P" * 36


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_inventory_lockfiles_and_ci_stay_offline():
    head = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert len(head) == 40
    handoff = _read("HANDOFF.md")
    assert "NOT READY" in handoff
    progress = _read("docs/parallel/intelligence-progress.md")
    assert BASE in progress
    assert "denied marker" in progress

    assert (ROOT / "backend" / "pyproject.toml").is_file()
    assert (ROOT / "backend" / "requirements.lock").is_file()
    assert (ROOT / "desktop" / "package-lock.json").is_file()
    assert (ROOT / "desktop" / "src-tauri" / "Cargo.lock").is_file()
    assert (ROOT / "android" / "gradlew").is_file()
    assert (ROOT / "desktop" / "smoke.mjs").is_file()
    assert (ROOT / "desktop" / "package.json").is_file()

    lock = _read("backend/requirements.lock")
    assert "fastapi==0.170.8" in lock
    assert "pytest==9.2.0" in lock
    assert "tzdata==2026.6" in lock
    workflow = _read(".github/workflows/ci.yml")
    assert "pip install -c requirements.lock" in workflow
    assert "secrets.GITHUB_TOKEN" in workflow
    assert "VAYU_ENCRYPTION_KEY" not in workflow
    assert "OPENAI_API_KEY" not in workflow
    assert "pytest -v" in workflow

    prereqs = _read("docs/parallel/platform-prereqs.md")
    assert "Python 3.12.10" in prereqs
    assert "Docker is not installed" in prereqs
    assert "Android unit checks were not run" in prereqs
    assert "Rust unit checks were not run" in prereqs

    central = subprocess.run(
        [
            "git",
            "-C",
            str(ROOT),
            "diff",
            "--name-only",
            BASE,
            "--",
            "docs/ax-current.csv",
            "docs/strict-verification.csv",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert central == ""

    ledger = ROOT / "docs" / "parallel" / "intelligence-ledger.csv"
    with ledger.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    counts = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    assert sum(counts.values()) == 2380
    assert counts.get("VERIFIED", 0) >= 1
    assert counts.get("NOT_RUN", 0) >= 1
    assert "NOT READY" in progress
    assert counts.get("BLOCKED", 0) >= 1


def test_advertised_tools_keep_authorization_bounds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii")))
    client = TestClient(app)
    client.headers["Authorization"] = (
        "Bearer " + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    version = client.get("/version").json()
    assert version["features"] == [
        "ask",
        "plan",
        "agent",
        "research",
        "skills",
        "pdf_xlsx_slides",
        "notes",
        "schedules",
    ]
    refused = client.post("/code/inspect", json={"project_name": "demo", "action": "execute"})
    assert refused.status_code == 403
