"""Handoff resume, secret marker scan, verified sample, and release hold."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "docs" / "parallel" / "intelligence-ledger.csv"
MARKER = "vayu-server-marker-ax232"


def _rows() -> list[dict[str, str]]:
    with LEDGER.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_ax013_and_ax302_handoff_names_branch_result_and_next_task():
    text = (ROOT / "HANDOFF.md").read_text(encoding="utf-8")
    assert "cursor/intelligence-backend-3fc5" in text
    assert "NOT READY" in text
    assert "Pytest" in text
    assert "Next offline package" in text
    assert "cursor/native-desktop-control-31a3" in text


def test_ax232_server_marker_is_absent_from_the_desktop_bundle(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_SERVER_MARKER", MARKER)
    monkeypatch.setenv("VAYU_PAIRING_KEY", "S" * 36)
    client = TestClient(
        create_app(
            VayuConfig(
                data_dir=tmp_path / "data",
                encryption_key=Fernet.generate_key().decode("ascii"),
            )
        )
    )
    health = client.get("/health")
    assert health.status_code == 200
    assert MARKER not in health.text
    roots = [ROOT / "desktop" / "src"]
    dist = ROOT / "desktop" / "dist"
    if dist.is_dir():
        roots.append(dist)
    hits = []
    scanned = 0
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            scanned += 1
            if MARKER.encode("utf-8") in path.read_bytes():
                hits.append(str(path.relative_to(ROOT)))
    assert scanned > 0
    assert hits == []


def test_ax281_one_verified_row_from_each_family_matches_the_provenance_digest():
    manifest = json.loads(
        (ROOT / "docs" / "parallel" / "evidence-provenance.json").read_text(encoding="utf-8")
    )
    by_id = {entry["id"]: entry for entry in manifest["entries"]}
    verified = [row for row in _rows() if row["status"] == "VERIFIED"]
    families = {}
    for row in verified:
        families.setdefault(row["family"], row)
    assert set(families) >= {"R", "AT", "EXEC", "WQ", "AX"}
    for row in families.values():
        entry = by_id[row["id"]]
        assert entry["commit"] == row["tested_sha"]
        assert entry["artifact_sha256"] == row["proof_sha256"]
        assert entry["runner"] == row["platform"]


def test_ax282_fixture_results_do_not_raise_the_verified_total():
    summary = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "ledger_counts.py")],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(summary.stdout)
    verified = sum(1 for row in _rows() if row["status"] == "VERIFIED")
    assert verified == 27
    assert payload["original_sets"]["R"]["counts"]["VERIFIED"] >= 1
    progress = (ROOT / "docs" / "parallel" / "intelligence-progress.md").read_text(encoding="utf-8")
    handoff = (ROOT / "HANDOFF.md").read_text(encoding="utf-8")
    assert "fixture" in progress.lower()
    assert "VERIFIED stays 27" in handoff


def test_ax293_blocked_rows_keep_the_unavailable_resource_and_next_action():
    text = (ROOT / "docs" / "parallel" / "blocked-items.md").read_text(encoding="utf-8")
    blocked = [row for row in _rows() if row["status"] == "BLOCKED"]
    assert len(blocked) == 6
    for row in blocked:
        assert row["id"] in text
        assert row["observed"]
    assert "Next action" in text


def test_ax294_missing_native_observation_keeps_release_not_ready():
    handoff = (ROOT / "HANDOFF.md").read_text(encoding="utf-8")
    progress = (ROOT / "docs" / "parallel" / "intelligence-progress.md").read_text(encoding="utf-8")
    assert "native" in handoff.lower()
    assert "NOT READY" in handoff
    assert "NOT READY" in progress
    assert "VERIFIED 27" in handoff
