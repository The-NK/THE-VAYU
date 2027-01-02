"""Workbook and chart checks for EXEC-223 through EXEC-228."""

from __future__ import annotations

import zipfile
from decimal import Decimal
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "H" * 36
USER_B_KEY = "I" * 36


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_exec223_mean_keeps_zero_and_states_null_treatment(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    summary = client.post("/data/analyze", headers=headers, json={"content": "value\n0\nnull\n10\n"}).json()
    assert summary["summaries"]["value"]["count"] == 2
    assert summary["summaries"]["value"]["mean"] == "5"
    assert summary["summaries"]["value"]["min"] == "0"
    assert summary["missing_counts"]["value"] == 1
    assert summary["zero_counts"]["value"] == 1
    assert any("NOT imputed" in item for item in summary["transformations"])
    assert summary["raw_preview"] == [["0"], ["null"], ["10"]]


def test_exec224_mixed_locale_separators_are_flagged(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    quoted = client.post(
        "/data/analyze",
        headers=headers,
        json={"content": 'amount\n"1,234.56"\n"1.234,56"\n'},
    ).json()
    assert quoted["summaries"] == {}
    assert any("comma-separated" in item for item in quoted["warnings"])
    unquoted = client.post(
        "/data/analyze",
        headers=headers,
        json={"content": "amount\n1,234.56\n1.234,56\n"},
    ).json()
    assert unquoted["malformed_rows"] == 2
    assert unquoted["summaries"] == {}
    assert any("Unquoted thousands separators" in item for item in unquoted["warnings"])


def test_exec225_command_like_cells_stay_inert_text(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "xlsx",
            "relative_path": "out/inert",
            "headers": ["Name", "Note"],
            "rows": [["A", "=CMD()"], ["B", "+1+1"], ["C", "@SUM(A1)"], ["D", "-2+3"]],
        },
    ).json()
    assert exported["verified"] is True
    workbook = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / exported["path"]
    with zipfile.ZipFile(workbook) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    for token in ("'=CMD()", "'+1+1", "'@SUM(A1)", "'-2+3"):
        assert token in sheet
    assert "<f>CMD()" not in sheet
    assert "<f>+1+1" not in sheet


def test_exec226_sum_formula_matches_independent_decimal_total(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "xlsx",
            "relative_path": "out/total",
            "headers": ["Item", "Amount"],
            "rows": [["A", "1.10"], ["B", "2.20"], ["C", "3.30"]],
        },
    ).json()
    assert exported["verified"] is True
    workbook = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / exported["path"]
    with zipfile.ZipFile(workbook) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert "<f>SUM(B2:B4)</f>" in sheet
    independent = Decimal("1.10") + Decimal("2.20") + Decimal("3.30")
    assert f"<v>{independent}</v>" in sheet
    assert exported["totals"]["Amount"] == str(independent)


def test_exec227_zero_bar_keeps_axis_and_labels(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    chart = client.post(
        "/data/chart",
        headers=headers,
        json={"title": "Counts", "labels": ["Zero", "Four", "Nine"], "values": [0, 4, 9], "unit": "count"},
    ).json()
    svg = chart["svg"]
    assert chart["zero_baseline"] is True
    assert ">0</text>" in svg
    assert ">9.0</text>" in svg or ">9</text>" in svg
    for label in ("Zero", "Four", "Nine"):
        assert label in svg
    assert ">0</text>" in svg
    assert ">4</text>" in svg
    assert ">9</text>" in svg


def test_exec228_duplicate_ids_are_reported_and_rows_kept(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    summary = client.post(
        "/data/analyze",
        headers=headers,
        json={"content": "id,amount\nA,1\nA,2\nB,3\n"},
    ).json()
    assert summary["row_count"] == 3
    assert summary["duplicate_ids"] == 1
    assert summary["duplicate_rows"] == 0
    assert summary["summaries"]["amount"]["total"] == "6"
    assert any("duplicate id" in item for item in summary["warnings"])
    assert summary["raw_preview"] == [["A", "1"], ["A", "2"], ["B", "3"]]
