"""Evidence map, blocker classes, dependency order, and retained tests."""

from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "docs" / "parallel" / "intelligence-ledger.csv"
BASELINE = "caf5fb63cc7f546c77072e76631d86d7ad40d736"
SHA = re.compile(r"^[0-9a-f]{40}$")


def _rows() -> list[dict[str, str]]:
    with LEDGER.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_ce007_verified_rows_keep_commit_platform_and_result():
    verified = [row for row in _rows() if row["status"] == "VERIFIED"]
    assert len(verified) == 27
    evidence = (ROOT / "docs" / "parallel" / "verified-evidence-map.md").read_text(encoding="utf-8")
    for row in verified:
        assert SHA.fullmatch(row["tested_sha"])
        assert row["platform"] == "windows-server-2022-vm"
        assert row["observed"]
        subprocess.run(
            ["git", "cat-file", "-e", row["tested_sha"]],
            cwd=ROOT,
            check=True,
        )
        assert row["id"] in evidence
        assert row["tested_sha"] in evidence


def test_ce008_blocked_items_name_class_owner_and_next_action():
    text = (ROOT / "docs" / "parallel" / "blocked-items.md").read_text(encoding="utf-8")
    blocked = [row["id"] for row in _rows() if row["status"] == "BLOCKED"]
    assert blocked == ["R76.05", "R94.05", "R122.03", "R122.07", "R142.01", "R159.06"]
    for identifier in blocked:
        assert identifier in text
    for label in (
        "missing live credential",
        "external approval",
        "physical or container runner",
        "missing code environment",
    ):
        assert label in text
    assert "Next action" in text
    assert "Responsible party" in text


def test_ce009_dependency_order_keeps_packaging_after_provider_gates():
    text = (ROOT / "docs" / "parallel" / "dependency-order.md").read_text(encoding="utf-8")
    provider = text.index("Provider tests")
    packaging = text.index("Native packaging")
    e2e = text.index("Cross-platform E2E")
    staging = text.index("Staging and deploy")
    assert provider < packaging < e2e < staging


def test_ax014_baseline_tests_remain_and_none_were_removed():
    baseline = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", BASELINE, "--", "backend/tests"],
        cwd=ROOT,
        text=True,
    ).splitlines()
    head = set(
        subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", "HEAD", "--", "backend/tests"],
            cwd=ROOT,
            text=True,
        ).splitlines()
    )
    assert baseline
    assert set(baseline) <= head
    inventory = (ROOT / "docs" / "parallel" / "test-inventory.md").read_text(encoding="utf-8")
    assert "removed no" in inventory
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "pytest -v" in workflow
    assert "--ignore" not in workflow
