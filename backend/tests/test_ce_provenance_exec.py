"""CE-015 binds each evidenced ledger row to commit, runner, date, and command."""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
LEDGER = ROOT / "docs" / "parallel" / "intelligence-ledger.csv"
EVIDENCED = {"IMPLEMENTED_NOT_VERIFIED", "VERIFIED", "BLOCKED"}


def test_ce015_manifest_binds_every_evidenced_row_and_broken_fixture_reproduces():
    sys.path.insert(0, str(ROOT / "scripts"))
    import evidence_provenance

    manifest = evidence_provenance.build()
    with LEDGER.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["status"] in EVIDENCED]
    assert manifest["entry_count"] == len(rows)
    by_id = {entry["id"]: entry for entry in manifest["entries"]}
    assert set(by_id) == {row["id"] for row in rows}
    for row in rows:
        entry = by_id[row["id"]]
        assert entry["commit"] == row["tested_sha"]
        assert entry["runner"] == row["platform"] == "windows-server-2022-vm"
        assert entry["date"]
        assert entry["command"]
        assert entry["artifact_sha256"] == row["proof_sha256"]
    broken = by_id["EXEC-014"]
    assert broken["command"] == "python -m pytest -q tests/fixtures/exec014_broken_fixture.py"
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/fixtures/exec014_broken_fixture.py"],
        cwd=BACKEND,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "EXEC-014 deterministic broken fixture" in (result.stdout + result.stderr)
