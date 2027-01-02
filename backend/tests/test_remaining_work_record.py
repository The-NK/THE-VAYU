"""Remaining-work groups and identifier continuity stay recorded."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "caf5fb63cc7f546c77072e76631d86d7ad40d736"


def test_remaining_work_record_keeps_ids_and_release_boundary():
    remaining = (ROOT / "docs/parallel/remaining-work.md").read_text(encoding="utf-8")
    report = (ROOT / "docs/parallel/owner-progress.md").read_text(encoding="utf-8")
    contract = (ROOT / "docs/contract.txt").read_text(encoding="utf-8")
    progress = (ROOT / "docs/parallel/intelligence-progress.md").read_text(encoding="utf-8")
    handoff = (ROOT / "HANDOFF.md").read_text(encoding="utf-8")
    ids = set(re.findall(r"^(R\d+\.\d+) ", contract, re.MULTILINE))
    for required in ("R01.01", "R52.09", "R53.01", "R76.09", "R77.01", "R95.09", "R96.01", "R160.09"):
        assert required in ids
    assert "R77.01" in remaining
    assert "1125 requirements and 280 scenarios" in remaining
    assert "agent, api, audit, desktop, intent, models, providers, research, safety, sandbox, skills, tools, and voice" in remaining
    assert "Live authorization" in remaining
    assert "Final review" in remaining
    assert "cursor/intelligence-backend-3fc5" in remaining
    assert BASE in remaining
    assert "NOT READY" in report
    assert "Agent C has not retested" in report
    assert "NOT READY" in progress
    assert "NOT READY" in handoff
    for package in (
        "agent",
        "api",
        "audit",
        "desktop",
        "intent",
        "models",
        "providers",
        "research",
        "safety",
        "sandbox",
        "skills",
        "tools",
        "voice",
    ):
        assert (ROOT / "backend/vayu_engine" / package).is_dir()
