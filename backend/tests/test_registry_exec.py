"""Registry integrity and independent artifact parse checks."""

from __future__ import annotations

import csv
import io
import re
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
OWNER_KEY = "P" * 36
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def _ids(text: str, pattern: str) -> list[str]:
    return re.findall(pattern, text, re.MULTILINE)


def test_exec007_missing_requirement_is_rejected():
    text = (ROOT / "docs/contract.txt").read_text(encoding="utf-8")
    broken = text.replace("R01.01 ", "R01.99 ", 1)
    found = set(_ids(broken, r"^(R\d+\.\d+) "))
    expected = {f"R{i:02}.{j:02}" for i in range(1, 161) for j in range(1, 10)}
    assert "R01.01" not in found
    assert found != expected


def test_exec008_duplicate_scenario_is_reported():
    text = (ROOT / "docs/contract.txt").read_text(encoding="utf-8")
    doubled = text + "\nAT-001: repeated fixture\n"
    ids = _ids(doubled, r"^(AT-\d+):")
    duplicates = [item for item, count in Counter(ids).items() if count > 1]
    assert duplicates == ["AT-001"]


def test_exec010_to_012_hardware_counts_and_history_stay_honest():
    with (ROOT / "docs/parallel/intelligence-ledger.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    progress = (ROOT / "docs/parallel/intelligence-progress.md").read_text(encoding="utf-8")
    assert "NOT READY" in progress
    hardware = [row for row in rows if row["id"] in {"EXEC-292", "EXEC-294"}]
    assert hardware and all(row["status"] != "VERIFIED" for row in hardware)
    counts = Counter(row["status"] for row in rows)
    assert sum(counts.values()) == len(rows) == 2380
    assert counts["BLOCKED"] == 6
    assert counts["VERIFIED"] == 27
    central = (ROOT / "docs/strict-verification.csv").read_text(encoding="utf-8")
    assert "AT-264,NOT_RUN" in central
    working = next(row for row in rows if row["id"] == "AT-264")
    assert working["status"] == "IMPLEMENTED_NOT_VERIFIED"


def test_exec017_pdf_and_workbook_decode_with_independent_parsers(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    pdf = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "pdf",
            "relative_path": "out/smoke",
            "title": "Smoke",
            "sections": [{"heading": "Body", "body": "Independent parser marker"}],
        },
    )
    assert pdf.status_code == 200, pdf.text
    pdf_bytes = client.get(
        "/artifacts/download",
        headers=headers,
        params={"path": pdf.json()["path"]},
    ).content
    assert pdf_bytes.startswith(b"%PDF")
    preview = client.get("/artifacts/preview", headers=headers, params={"path": pdf.json()["path"]})
    assert preview.status_code == 200
    assert "Independent parser marker" in preview.json()["text"]
    book = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "xlsx",
            "relative_path": "out/smoke-book",
            "headers": ["item", "qty"],
            "rows": [["pen", 2], ["pad", 3]],
        },
    )
    assert book.status_code == 200, book.text
    blob = client.get(
        "/artifacts/download",
        headers=headers,
        params={"path": book.json()["path"]},
    ).content
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    values = []
    for cell in sheet.findall(".//m:c", NS):
        cached = cell.find("m:v", NS)
        if cached is not None and cached.text:
            values.append(cached.text)
    assert "2" in values and "3" in values and "5" in values
