"""CE-138 working-ledger counts keep the original denominators."""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "docs" / "parallel" / "intelligence-ledger.csv"
STATUSES = ("VERIFIED", "FAILED", "BLOCKED", "IMPLEMENTED_NOT_VERIFIED", "NOT_RUN")


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rows() -> list[dict[str, str]]:
    with LEDGER.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_ce138_counts_keep_original_denominators_and_leave_central_ledgers():
    central = [ROOT / "docs" / "ax-current.csv", ROOT / "docs" / "strict-verification.csv"]
    before = {path.name: _digest(path) for path in central}
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "ledger_counts.py")],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    summary = json.loads(result.stdout)
    rows = _rows()
    ids = [row["id"] for row in rows]
    assert len(ids) == len(set(ids))
    assert summary["duplicate_checks"] == 0
    assert summary["preserved_ids_added_to_denominator"] is False
    assert summary["original_sets"]["R"]["original_denominator"] == 1440
    assert summary["original_sets"]["AT"]["original_denominator"] == 385
    assert summary["original_sets"]["EXEC"]["original_denominator"] == 342
    assert summary["original_sets"]["R"]["preserved_retained"] == 1125
    assert summary["original_sets"]["AT"]["preserved_retained"] == 280
    assert summary["original_sets"]["R"]["inflated_denominator_rejected"] == 1440 + 1125
    assert summary["original_sets"]["AT"]["inflated_denominator_rejected"] == 385 + 280
    assert summary["original_sets"]["R"]["original_denominator"] != 1440 + 1125
    assert summary["original_sets"]["AT"]["original_denominator"] != 385 + 280
    for family, denominator in (("R", 1440), ("AT", 385), ("EXEC", 342)):
        subset = [row for row in rows if row["family"] == family]
        counts = Counter(row["status"] for row in subset)
        reported = summary["original_sets"][family]
        assert reported["assigned_rows"] == len(subset)
        assert reported["assigned_rows"] <= denominator
        assert reported["counts"] == {status: counts.get(status, 0) for status in STATUSES}
        assert sum(reported["counts"].values()) == reported["assigned_rows"]
    assigned = (
        summary["original_sets"]["R"]["assigned_rows"]
        + summary["original_sets"]["AT"]["assigned_rows"]
        + summary["original_sets"]["EXEC"]["assigned_rows"]
        + sum(item["assigned_rows"] for item in summary["separate_families"].values())
    )
    assert assigned == summary["working_rows"] == len(rows)
    assert summary["central_ledgers_rewritten"] is False
    after = {path.name: _digest(path) for path in central}
    assert after == before
