"""CE-010 keeps one formal AT ID as one scenario across repeated evidence."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
LEDGER = ROOT / "docs" / "parallel" / "intelligence-ledger.csv"
FIXTURE = "tests/test_universal_acceptance.py::test_at345_delayed_response_verifies_the_note_before_retry"
AT_ID = "AT-345"


def _scenario_count(paths: list[Path]) -> int:
    ids = set()
    for path in paths:
        payload = json.loads(path.read_text(encoding="utf-8"))
        ids.add(payload["at_id"])
    return len(ids)


def test_ce010_repeated_fixture_keeps_one_formal_scenario(tmp_path):
    evidence = []
    for runner in ("runner-a", "runner-b"):
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", FIXTURE],
            cwd=BACKEND,
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert "1 passed" in result.stdout
        assert "skipped" not in result.stdout
        path = tmp_path / f"{runner}.json"
        path.write_text(
            json.dumps({"at_id": AT_ID, "runner": runner, "fixture": FIXTURE}),
            encoding="utf-8",
        )
        evidence.append(path)
    assert len(evidence) == 2
    assert _scenario_count(evidence) == 1
    with LEDGER.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["id"] == AT_ID]
    assert len(rows) == 1
    assert rows[0]["family"] == "AT"
