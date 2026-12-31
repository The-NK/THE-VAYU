"""Earlier Supreme baseline counts stay separate from current branch evidence."""

from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_supreme_baseline_review_keeps_reported_counts_honest():
    review = (ROOT / "docs/parallel/supreme-baseline-review.md").read_text(encoding="utf-8")
    contract = (ROOT / "docs/contract.txt").read_text(encoding="utf-8")
    trace = (ROOT / "docs/traceability.md").read_text(encoding="utf-8")
    matrix = (ROOT / "docs/acceptance-matrix.md").read_text(encoding="utf-8")
    assert "origin/vayu/private-voice" in review
    assert "6ca196ed583eddee9a299c8ea0ffe3032bd6d433" in review
    assert "4f17931" in review
    assert "387 verified of 468" in review
    assert "72 verified scenarios does not match" in review
    assert "73 verified of 102" in review
    assert "51 implemented-not-verified" in review
    assert "30 blocked" in review
    assert "R53.06 stays open" in review
    assert "Intelligence ledger rows: 2380" in review
    assert "387" in trace
    assert "**73**" in matrix
    ids = re.findall(r"^(R\d+\.\d+) ", contract, re.MULTILINE)
    original = [item for item in ids if int(item[1:].split(".", 1)[0]) <= 52]
    assert len(original) == 468
    assert original[0] == "R01.01"
    assert original[-1] == "R52.09"
    scenarios = re.findall(r"^(AT-\d+):", contract, re.MULTILINE)
    assert sum(1 for item in scenarios if 1 <= int(item.split("-")[1]) <= 102) == 102
    for name in (
        "docs/traceability.md",
        "docs/acceptance-matrix.md",
        "HANDOFF.md",
        "docs/verification.md",
        "docs/evidence-manifest.md",
    ):
        assert (ROOT / name).is_file()
    with (ROOT / "docs/parallel/intelligence-ledger.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2380
    assert sum(1 for row in rows if row["status"] == "VERIFIED") != 387
