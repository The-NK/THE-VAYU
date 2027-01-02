"""Bind working-ledger evidence rows to commit, runner, date, and command."""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs" / "parallel" / "intelligence-ledger.csv"
PROGRESS = ROOT / "docs" / "parallel" / "intelligence-progress.md"
OUTPUT = ROOT / "docs" / "parallel" / "evidence-provenance.json"
EVIDENCED = {"IMPLEMENTED_NOT_VERIFIED", "VERIFIED", "BLOCKED"}
SHA_LINE = re.compile(
    r"Tested source SHA:\s*`?([0-9a-f]{40})`?\.\s*(.+)$",
    re.MULTILINE,
)
OBSERVED_LINE = re.compile(
    r"Observed on `([0-9a-f]{40})`:\s*(.+)$",
    re.MULTILINE,
)
DIGEST_LINE = re.compile(r"Pytest log digest:\s*`([0-9a-f]{64})`")


def _ensure_commit(sha: str) -> None:
    probe = subprocess.run(
        ["git", "cat-file", "-e", sha],
        cwd=ROOT,
        check=False,
        capture_output=True,
    )
    if probe.returncode == 0:
        return
    subprocess.run(
        ["git", "fetch", "--unshallow", "origin"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    probe = subprocess.run(
        ["git", "cat-file", "-e", sha],
        cwd=ROOT,
        check=False,
        capture_output=True,
    )
    if probe.returncode != 0:
        subprocess.run(
            ["git", "fetch", "origin", sha],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )


def _commit_date(sha: str) -> str:
    _ensure_commit(sha)
    result = subprocess.run(
        ["git", "show", "-s", "--format=%cI", sha],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    date = result.stdout.strip()
    if not date:
        raise SystemExit(f"missing commit date for {sha}")
    return date


def _wave_records() -> dict[str, str]:
    text = PROGRESS.read_text(encoding="utf-8")
    records: dict[str, str] = {}
    for match in SHA_LINE.finditer(text):
        record = match.group(2).strip()
        previous = records.get(match.group(1), "")
        if "ruff" in previous and "pytest" in previous and not (
            "ruff" in record and "pytest" in record
        ):
            continue
        records[match.group(1)] = record
    for match in OBSERVED_LINE.finditer(text):
        tail = text[match.end() : match.end() + 400]
        digest = DIGEST_LINE.search(tail)
        record = match.group(2).strip()
        if digest:
            record = f"{record} Pytest digest {digest.group(1)}."
        records.setdefault(match.group(1), record)
    return records


def _command(record: str) -> str:
    if "broken fixture" in record:
        return "python -m pytest -q tests/fixtures/exec014_broken_fixture.py"
    if "pytest" not in record or "ruff" not in record:
        raise SystemExit("wave record does not name the verification command")
    pytest_cmd = "python -m pytest -q -rs" if "0 skipped" in record or "-rs" in record else "python -m pytest -q"
    return (
        "python -m ruff check vayu_engine tests; "
        "python ../scripts/check_contract.py; "
        f"{pytest_cmd}"
    )


def build() -> dict:
    records = _wave_records()
    with LEDGER.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["status"] in EVIDENCED]
    entries = []
    dates: dict[str, str] = {}
    for row in rows:
        sha = row["tested_sha"]
        if sha not in records:
            raise SystemExit(f"no wave record for {row['id']} at {sha}")
        if row["proof_sha256"] not in records[sha]:
            raise SystemExit(f"digest mismatch for {row['id']} at {sha}")
        if sha not in dates:
            dates[sha] = _commit_date(sha)
        command = _command(records[sha])
        entries.append(
            {
                "id": row["id"],
                "commit": sha,
                "runner": row["platform"],
                "date": dates[sha],
                "command": command,
                "artifact_sha256": row["proof_sha256"],
                "wave_record": records[sha],
            }
        )
        missing = [key for key in ("commit", "runner", "date", "command") if not entries[-1][key]]
        if missing:
            raise SystemExit(f"{row['id']} missing {missing}")
    return {
        "ledger": "docs/parallel/intelligence-ledger.csv",
        "entry_count": len(entries),
        "entries": entries,
    }


def main() -> None:
    manifest = build()
    OUTPUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"entry_count": manifest["entry_count"], "path": str(OUTPUT.relative_to(ROOT))}))


if __name__ == "__main__":
    main()
    sys.exit(0)
