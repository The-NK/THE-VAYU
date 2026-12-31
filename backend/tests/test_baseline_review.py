"""Historical baseline counts stay separate from current branch evidence."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_baseline_review_keeps_historical_counts_and_current_limits():
    review = (ROOT / "docs/parallel/baseline-review.md").read_text(encoding="utf-8")
    contract = (ROOT / "docs/contract.txt").read_text(encoding="utf-8")
    progress = (ROOT / "docs/parallel/intelligence-progress.md").read_text(encoding="utf-8")
    runbook = (ROOT / "docs/native-blocker-runbook.md").read_text(encoding="utf-8")
    assert "589 verified requirements out of 684" in review
    assert "124 verified scenarios out of 163" in review
    assert "does not treat those historical totals as current verification" in review
    assert "Count: 95." in review
    assert "Count: 39." in review
    assert "- R76.09" in review or "R76.09" in review
    assert "AT-003" in review
    assert "R01.01" in contract
    assert "R76.09" in contract
    assert "AT-001" in contract
    assert "AT-163" in contract
    assert "caec208" in review
    assert "NOT READY" in runbook
    assert "Tavily or Brave credential" in review
    assert "physical Android device" in review
    assert "explicit owner approval" in review
    assert "historical 52-test count is not the current denominator" in review
    assert (ROOT / "backend/Dockerfile").is_file()
    assert "Tested source SHA:" in progress

    with (ROOT / "docs/parallel/intelligence-ledger.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    verified = sum(1 for row in rows if row["status"] == "VERIFIED")
    assert verified != 589
    assert any(row["id"] == "R77.02" for row in rows)
    assert any(row["status"] == "NOT_RUN" for row in rows)
