"""Spreadsheet numerical workflow with blanks, refusal, and resume before write."""

from __future__ import annotations

import csv
import io
import zipfile
from decimal import Decimal
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "1" * 36
USER_B_KEY = "2" * 36
CSV = "item,amount\nalpha,10\nbeta,\ngamma,-3\ndelta,5\n"
MALFORMED = "item,amount\nalpha,10\nbeta,nope\n"
INJECTED = "item,amount\n=CMD|'/C calc'!A0,4\nhosting,6\n"


def _make(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _grant(client: TestClient, headers: dict[str, str]) -> None:
    granted = client.patch("/permissions/files.sandbox", headers=headers, json={"granted": True})
    assert granted.status_code == 200, granted.text


def _independent_total(content: str) -> Decimal:
    rows = list(csv.reader(io.StringIO(content)))
    total = Decimal(0)
    for row in rows[1:]:
        if len(row) < 2 or not row[1].strip():
            continue
        total += Decimal(row[1].strip())
    return total


def _sheet_xml(app, name: str) -> str:
    path = next(app.state.vayu.config.data_dir.rglob(name))
    with zipfile.ZipFile(path) as archive:
        assert "xl/worksheets/sheet1.xml" in archive.namelist()
        return archive.read("xl/worksheets/sheet1.xml").decode("utf-8")


def test_wq257_sheet_totals_match_independent_sum_and_keep_the_blank(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    started = client.post(
        "/workflows/sheet",
        headers=owner,
        json={"content": CSV, "relative_path": "out/wq257"},
    )
    assert started.status_code == 200, started.text
    body = started.json()
    assert body["status"] == "completed"
    assert body["analysis"]["missing_counts"]["amount"] == 1
    expected = str(_independent_total(CSV))
    assert body["artifact"]["totals"]["amount"] == expected
    assert body["artifact"]["verified"] is True
    xml = _sheet_xml(app, "wq257.xlsx")
    assert "<f>SUM(B2:B5)</f>" in xml
    assert expected == "12"


def test_wq258_sheet_preview_writes_no_workbook(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    preview = client.post(
        "/workflows/sheet/preview",
        headers=owner,
        json={"content": CSV, "relative_path": "out/wq258"},
    )
    assert preview.status_code == 200, preview.text
    assert preview.json()["written"] is False
    assert preview.json()["dispatched"] is False
    assert not list(app.state.vayu.config.data_dir.rglob("wq258.xlsx"))


def test_wq259_malformed_amount_writes_no_workbook(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    refused = client.post(
        "/workflows/sheet",
        headers=owner,
        json={"content": MALFORMED, "relative_path": "out/wq259"},
    )
    assert refused.status_code == 422
    assert "No spreadsheet was written" in refused.json()["detail"]
    assert not list(app.state.vayu.config.data_dir.rglob("wq259.xlsx"))


def test_wq260_formula_text_is_neutralized(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    started = client.post(
        "/workflows/sheet",
        headers=owner,
        json={"content": INJECTED, "relative_path": "out/wq260"},
    )
    assert started.status_code == 200, started.text
    xml = _sheet_xml(app, "wq260.xlsx")
    assert "'=CMD" in xml
    assert "<f>SUM(B2:B3)</f>" in xml
    assert started.json()["artifact"]["totals"]["amount"] == "10"


def test_wq261_stop_before_write_keeps_the_analysis(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    stopped = client.post(
        "/workflows/sheet",
        headers=owner,
        json={"content": CSV, "relative_path": "out/wq261", "halt_before_write": True},
    )
    assert stopped.status_code == 200, stopped.text
    body = stopped.json()
    assert body["status"] == "analyzed"
    assert body["analysis_calls"] == 1
    assert body["export_count"] == 0
    assert body["artifact"] is None
    assert body["analysis"]["summaries"]
    assert not list(app.state.vayu.config.data_dir.rglob("wq261.xlsx"))


def test_wq262_resume_writes_once_without_reanalyzing(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    stopped = client.post(
        "/workflows/sheet",
        headers=owner,
        json={"content": CSV, "relative_path": "out/wq262", "halt_before_write": True},
    ).json()
    restarted = TestClient(create_app(cfg))
    resumed_owner = _pair(restarted)
    restarted.patch("/permissions/files.sandbox", headers=resumed_owner, json={"granted": True})
    hidden = restarted.post(
        "/workflows/sheet/resume",
        headers=_pair(restarted, USER_B_KEY),
        json={"workflow_id": stopped["workflow_id"]},
    )
    assert hidden.status_code == 404
    resumed = restarted.post(
        "/workflows/sheet/resume",
        headers=resumed_owner,
        json={"workflow_id": stopped["workflow_id"]},
    )
    assert resumed.status_code == 200, resumed.text
    body = resumed.json()
    assert body["status"] == "completed"
    assert body["analysis_calls"] == 1
    assert body["export_count"] == 1
    assert body["artifact"]["totals"]["amount"] == "12"
    again = restarted.post(
        "/workflows/sheet/resume",
        headers=resumed_owner,
        json={"workflow_id": stopped["workflow_id"]},
    ).json()
    assert again["export_count"] == 1
    assert again["analysis_calls"] == 1


def test_wq263_repeat_after_malformed_input_still_exports_the_total(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    refused = client.post(
        "/workflows/sheet",
        headers=owner,
        json={"content": MALFORMED, "relative_path": "out/wq263-bad"},
    )
    assert refused.status_code == 422
    repeated = client.post(
        "/workflows/sheet",
        headers=owner,
        json={"content": CSV, "relative_path": "out/wq263"},
    )
    assert repeated.status_code == 200, repeated.text
    assert repeated.json()["artifact"]["totals"]["amount"] == "12"
    assert "<f>SUM(B2:B5)</f>" in _sheet_xml(app, "wq263.xlsx")
