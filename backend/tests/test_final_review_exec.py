"""Final review gates that must stay honest without a device or live model."""

from __future__ import annotations

import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "L" * 36


def _rows() -> list[dict[str, str]]:
    with (ROOT / "docs/parallel/intelligence-ledger.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_exec331_contract_and_ledger_ids_are_complete_and_unique():
    checked = subprocess.run(
        [sys.executable, str(ROOT / "scripts/check_contract.py")],
        check=False,
        capture_output=True,
        text=True,
    )
    assert checked.returncode == 0, checked.stderr
    assert "1440 requirements, 385 scenarios, 342 supplemental fixtures" in checked.stdout
    rows = _rows()
    ids = [row["id"] for row in rows]
    assert len(ids) == 2380
    assert len(ids) == len(set(ids))
    verified = [row["id"] for row in rows if row["status"] == "VERIFIED"]
    assert len(verified) == 27
    assert len(verified) == len(set(verified))
    assert Counter(row["status"] for row in rows)["BLOCKED"] == 6


def test_exec332_to_336_native_live_and_release_gates_stay_open():
    rows = {row["id"]: row for row in _rows()}
    assert rows["EXEC-292"]["status"] == "NOT_RUN"
    assert rows["EXEC-294"]["status"] == "NOT_RUN"
    assert rows["EXEC-296"]["status"] == "NOT_RUN"
    for ident in ("R76.05", "R94.05", "R122.03", "R122.07", "R142.01", "R159.06"):
        assert rows[ident]["status"] == "BLOCKED"
    verified_text = " ".join(row["observed"] for row in rows.values() if row["status"] == "VERIFIED")
    assert "NVDA" not in verified_text
    assert "TalkBack" not in verified_text
    review = (ROOT / "docs/parallel/final-review.md").read_text(encoding="utf-8")
    progress = (ROOT / "docs/parallel/intelligence-progress.md").read_text(encoding="utf-8")
    runbook = (ROOT / "docs/native-blocker-runbook.md").read_text(encoding="utf-8")
    assert "NOT READY" in review
    assert "NOT READY" in progress
    assert "NOT READY" in runbook
    assert "No owner-approved model call" in review
    assert "NVDA and TalkBack were not run" in review
    assert "cursor/intelligence-backend-3fc5" in progress
    assert "A skip is not a pass" in progress


def test_exec338_diagnostics_expose_no_secret(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    body = client.get("/diagnostics", headers={"Authorization": f"Bearer {token}"}).json()
    rendered = str(body)
    assert body["secrets_exposed"] is False
    assert OWNER_KEY not in rendered
    assert "sk-" not in rendered
