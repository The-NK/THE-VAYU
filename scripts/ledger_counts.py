"""Emit machine-readable working-ledger counts without changing any ledger."""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs" / "parallel" / "intelligence-ledger.csv"
ORIGINAL = {"R": 1440, "AT": 385, "EXEC": 342}
PRESERVED = {"R": 1125, "AT": 280}
STATUSES = ("VERIFIED", "FAILED", "BLOCKED", "IMPLEMENTED_NOT_VERIFIED", "NOT_RUN")
ID_PATTERNS = {
    "R": re.compile(r"^R(\d{2,3})\.(\d{2})$"),
    "AT": re.compile(r"^AT-(\d{3})$"),
    "EXEC": re.compile(r"^EXEC-(\d{3})$"),
}


def _in_original_set(family: str, ident: str) -> bool:
    match = ID_PATTERNS[family].match(ident)
    if match is None:
        return False
    if family == "R":
        module, item = int(match.group(1)), int(match.group(2))
        return 1 <= module <= 160 and 1 <= item <= 9
    number = int(match.group(1))
    limit = 385 if family == "AT" else 342
    return 1 <= number <= limit


def _contract_totals() -> dict[str, int]:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_contract.py")],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    text = result.stdout
    retained_r = re.search(r"Retained (\d+)/(\d+) requirements", text)
    retained_at = re.search(r"and (\d+)/(\d+) scenarios", text)
    totals = re.search(
        r"Total (\d+) requirements, (\d+) scenarios, (\d+) supplemental fixtures",
        text,
    )
    if retained_r is None or retained_at is None or totals is None:
        raise SystemExit("contract check did not report original denominators")
    reported = {
        "R": int(totals.group(1)),
        "AT": int(totals.group(2)),
        "EXEC": int(totals.group(3)),
        "preserved_R": int(retained_r.group(1)),
        "preserved_AT": int(retained_at.group(1)),
    }
    if (
        reported["R"] != ORIGINAL["R"]
        or reported["AT"] != ORIGINAL["AT"]
        or reported["EXEC"] != ORIGINAL["EXEC"]
        or int(retained_r.group(2)) != PRESERVED["R"]
        or int(retained_at.group(2)) != PRESERVED["AT"]
    ):
        raise SystemExit("contract denominators changed")
    return reported


def summarize(path: Path = LEDGER) -> dict:
    contract = _contract_totals()
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate ledger ids")
    sets = {}
    for family, denominator in ORIGINAL.items():
        subset = [row for row in rows if row["family"] == family]
        outside = [row["id"] for row in subset if not _in_original_set(family, row["id"])]
        if outside:
            raise SystemExit(f"{family} ids outside the original set: {outside[:5]}")
        if len(subset) > denominator:
            raise SystemExit(f"{family} assigned rows exceed the original denominator")
        counts = Counter(row["status"] for row in subset)
        unknown = sorted(set(counts) - set(STATUSES))
        if unknown:
            raise SystemExit(f"{family} has unknown status {unknown}")
        inflated = denominator + PRESERVED.get(family, 0)
        sets[family] = {
            "original_denominator": denominator,
            "preserved_retained": PRESERVED.get(family, 0),
            "assigned_rows": len(subset),
            "inflated_denominator_rejected": inflated,
            "counts": {status: counts.get(status, 0) for status in STATUSES},
        }
        if sets[family]["original_denominator"] != contract[family]:
            raise SystemExit(f"{family} denominator does not match the contract")
        if sum(sets[family]["counts"].values()) != len(subset):
            raise SystemExit(f"{family} status counts do not match assigned rows")
        if len({row["id"] for row in subset}) != len(subset):
            raise SystemExit(f"{family} contains duplicate checks")
    separate = {}
    for family in ("AX", "CE", "BX", "WQ"):
        subset = [row for row in rows if row["family"] == family]
        counts = Counter(row["status"] for row in subset)
        separate[family] = {
            "assigned_rows": len(subset),
            "counts": {status: counts.get(status, 0) for status in STATUSES},
        }
    return {
        "ledger": "docs/parallel/intelligence-ledger.csv",
        "working_rows": len(rows),
        "original_sets": sets,
        "separate_families": separate,
        "preserved_ids_added_to_denominator": False,
        "duplicate_checks": 0,
        "central_ledgers_rewritten": False,
    }


def main() -> None:
    print(json.dumps(summarize(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
