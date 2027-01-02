"""AX-19.1 product adapter against the unchanged 350 calculation fixtures."""

from __future__ import annotations

import json
import os
from pathlib import Path

from vayu_engine.tools.boundaries import calculate

REPO_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "calculations.json"
ENV_FIXTURE = Path(os.environ["VAYU_CALC_FIXTURES"]) if os.environ.get("VAYU_CALC_FIXTURES") else None
FIXTURE = ENV_FIXTURE if ENV_FIXTURE is not None and ENV_FIXTURE.is_file() else REPO_FIXTURE


def test_product_adapter_matches_350_calculation_fixtures():
    assert FIXTURE.is_file(), "calculation fixture file is missing"
    rows = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(rows) == 350
    mismatches = []
    for row in rows:
        observed = calculate(row["id"].split("-")[0], row["args"])
        if observed != row["expected"]:
            mismatches.append(row["id"])
    assert mismatches == []
