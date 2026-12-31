"""AX-19.1 product adapter against the unchanged 350 calculation fixtures."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from vayu_engine.tools.boundaries import calculate

FIXTURE = Path(os.environ["VAYU_CALC_FIXTURES"]) if os.environ.get("VAYU_CALC_FIXTURES") else Path()


@pytest.mark.skipif(not FIXTURE.is_file(), reason="calculation fixture file is not on this runner")
def test_product_adapter_matches_350_calculation_fixtures():
    rows = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(rows) == 350
    mismatches = []
    for row in rows:
        observed = calculate(row["id"].split("-")[0], row["args"])
        if observed != row["expected"]:
            mismatches.append(row["id"])
    assert mismatches == []
