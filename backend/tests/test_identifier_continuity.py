"""New identifiers were added without rewriting old contract text or central ledgers."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_old_identifiers_keep_their_wording_and_blocked_rows():
    contract = (ROOT / "docs/contract.txt").read_text(encoding="utf-8")
    assert "R01.01 [P0] Identify active branch, HEAD, dirty state and current handoff before edits." in contract
    assert "R52.09 [P0] Ask for release approval before public deployment, merge or distribution." in contract
    assert "AT-001: Baseline reproduction" in contract
    assert "AT-102: Final smoke test" in contract
    assert "R160.01 [P0] Reconcile every historical requirement identifier and acceptance case after upgrade." in contract
    assert "AT-385: Final decision" in contract
    rows = list(
        csv.DictReader((ROOT / "docs/strict-verification.csv").open(encoding="utf-8", newline=""))
    )
    assert len(rows) == 2997
    counts = Counter(row["Status"] for row in rows)
    assert counts["BLOCKED"] == 380
    progress = (ROOT / "docs/parallel/intelligence-progress.md").read_text(encoding="utf-8")
    assert "docs/ax-current.csv" in progress
    assert "docs/strict-verification.csv" in progress
    assert "left unchanged" in progress
