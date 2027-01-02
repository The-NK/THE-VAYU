"""Backend checks for workbook references, locale display, migration, and the model catalog."""

from __future__ import annotations

import gc
import re
import shutil
import sqlite3
import zipfile
from datetime import date
from decimal import Decimal
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.models.sqlite_store import SQLiteDurableStore

OWNER_KEY = "4" * 36
REPO = Path(__file__).resolve().parents[2]
EXCEL_EPOCH = date(1899, 12, 30)


def _make(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, object, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _sheet(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        return archive.read("xl/worksheets/sheet1.xml").decode("utf-8")


def _cells(sheet: str) -> dict[str, dict[str, str]]:
    found: dict[str, dict[str, str]] = {}
    for match in re.finditer(r"<c r=\"([A-Z]+[0-9]+)\"([^>]*)>(.*?)</c>", sheet):
        ref, attrs, body = match.group(1), match.group(2), match.group(3)
        formula = re.search(r"<f>(.*?)</f>", body)
        value = re.search(r"<v>(.*?)</v>", body)
        text = re.search(r"<t>(.*?)</t>", body)
        found[ref] = {
            "attrs": attrs,
            "formula": formula.group(1) if formula else "",
            "value": value.group(1) if value else "",
            "text": text.group(1) if text else "",
        }
    return found


def _format_amount(value: Decimal, locale: str, *, currency: bool = False) -> str:
    quantized = f"{value:.2f}"
    whole, frac = quantized.split(".")
    sign = ""
    if whole.startswith("-"):
        sign = "-"
        whole = whole[1:]
    groups: list[str] = []
    while whole:
        groups.append(whole[-3:])
        whole = whole[:-3]
    if locale.lower().startswith("de"):
        grouped = ".".join(reversed(groups))
        rendered = f"{sign}{grouped},{frac}"
    else:
        grouped = ",".join(reversed(groups))
        rendered = f"{sign}{grouped}.{frac}"
    if currency:
        return f"INR {rendered}"
    return rendered


def test_ce066_workbook_references_recalculate_and_show_zero_division(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    plain = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "xlsx",
            "relative_path": "out/ce066-plain",
            "headers": ["Item", "Amount"],
            "rows": [["A", "1.10"], ["B", "2.20"], ["C", "3.30"]],
        },
    )
    assert plain.status_code == 200, plain.text
    assert plain.json()["formulas"] == ["SUM(B2:B4)"]
    exported = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "xlsx",
            "relative_path": "out/ce066",
            "headers": ["Item", "Amount"],
            "rows": [["A", "1.10"], ["B", "2.20"], ["C", "3.30"]],
            "include_references": True,
        },
    )
    assert exported.status_code == 200, exported.text
    body = exported.json()
    assert body["verified"] is True
    workbook = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir / body["path"]
    cells = _cells(_sheet(workbook))
    amounts = [Decimal(cells[f"B{row}"]["value"]) for row in (2, 3, 4)]
    independent_total = sum(amounts, Decimal(0))
    assert cells["B5"]["formula"] == "SUM(B2:B4)"
    assert Decimal(cells["B5"]["value"]) == independent_total
    assert cells["C2"]["formula"] == "B2"
    assert Decimal(cells["C2"]["value"]) == amounts[0]
    assert cells["D2"]["formula"] == "B2/$B$5"
    assert Decimal(cells["D2"]["value"]) == amounts[0] / independent_total
    assert cells["E2"]["formula"] == "B2/0"
    assert cells["E2"]["value"] == "#DIV/0!"
    assert 't="e"' in cells["E2"]["attrs"]
    rejected = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "xlsx",
            "relative_path": "out/ce066-bad",
            "headers": ["Item", "Amount"],
            "rows": [["A", "1.10"], ["B", "=CMD()"]],
            "include_references": True,
        },
    )
    assert rejected.status_code == 422
    assert "No spreadsheet was written" in rejected.text
    assert not list(app.state.vayu.config.data_dir.rglob("ce066-bad.xlsx"))
    zero = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "xlsx",
            "relative_path": "out/ce066-zero",
            "headers": ["Item", "Amount"],
            "rows": [["A", "0"], ["B", "0"]],
            "include_references": True,
        },
    )
    assert zero.status_code == 200, zero.text
    zero_book = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir / zero.json()["path"]
    zero_cells = _cells(_sheet(zero_book))
    assert zero_cells["D2"]["value"] == "#DIV/0!"
    assert zero_cells["D2"]["formula"] == "B2/$B$4"


def test_ce067_locale_workbook_keeps_types_and_telugu_labels(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    exported = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "xlsx",
            "relative_path": "out/ce067",
            "headers": ["నెల", "మొత్తం", "తేదీ"],
            "rows": [["జనవరి", "INR 1250.50", "2026-01-15"]],
            "locale": "en-IN",
        },
    )
    assert exported.status_code == 200, exported.text
    workbook = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir / exported.json()["path"]
    with zipfile.ZipFile(workbook) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
        styles = archive.read("xl/styles.xml").decode("utf-8")
        custom = archive.read("docProps/custom.xml").decode("utf-8")
    cells = _cells(sheet)
    assert "en-IN" in custom
    assert "INR" in styles and "YYYY-MM-DD" in styles
    assert cells["A1"]["text"] == "నెల"
    assert cells["A2"]["text"] == "జనవరి"
    assert 't="inlineStr"' not in cells["B2"]["attrs"]
    assert Decimal(cells["B2"]["value"]) == Decimal("1250.50")
    assert 's="1"' in cells["B2"]["attrs"]
    serial = int(cells["C2"]["value"])
    assert date.fromordinal(EXCEL_EPOCH.toordinal() + serial) == date(2026, 1, 15)
    assert 's="2"' in cells["C2"]["attrs"]
    assert _format_amount(Decimal(cells["B2"]["value"]), "en-IN", currency=True) == "INR 1,250.50"
    german = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "xlsx",
            "relative_path": "out/ce067-de",
            "headers": ["Label", "Amount"],
            "rows": [["Probe", "1250.50"]],
            "locale": "de-DE",
        },
    )
    assert german.status_code == 200, german.text
    german_book = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir / german.json()["path"]
    german_cells = _cells(_sheet(german_book))
    assert Decimal(german_cells["B2"]["value"]) == Decimal("1250.50")
    assert _format_amount(Decimal(german_cells["B2"]["value"]), "de-DE") == "1.250,50"


def test_ce111_schema_upgrade_keeps_note_task_and_approval(tmp_path, monkeypatch):
    cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    client.patch("/permissions/apps.messaging", headers=owner, json={"granted": True})
    note = client.post(
        "/notes", headers=owner, json={"title": "Upgrade", "content": "kept"}
    ).json()
    pending = client.post(
        "/commands",
        headers=owner,
        json={"text": "Send message to Ada saying hello", "mode": "agent"},
    ).json()
    assert pending["status"] == "awaiting_confirmation"
    app.state.vayu.sqlite.consume_approval_atomic(
        approval_id="apr_old",
        task_id=pending["task_id"],
        payload_digest="digest-old",
    )
    db_path = cfg.data_dir / "vayu_state.db"
    del client
    del app
    gc.collect()
    schema_one = tmp_path / "schema1.db"
    conn = sqlite3.connect(schema_one)
    conn.executescript(
        """
        CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
        CREATE TABLE consumed_approvals (
            approval_id TEXT PRIMARY KEY,
            task_id TEXT NOT NULL,
            payload_digest TEXT NOT NULL,
            consumed_at TEXT NOT NULL
        );
        CREATE TABLE schedules (
            schedule_id TEXT PRIMARY KEY,
            account_id TEXT NOT NULL,
            title TEXT NOT NULL,
            timezone TEXT NOT NULL,
            interval_minutes INTEGER NOT NULL,
            next_run_utc TEXT NOT NULL,
            end_at_utc TEXT,
            status TEXT NOT NULL,
            run_count INTEGER NOT NULL DEFAULT 0,
            last_run_slot TEXT,
            created_at TEXT NOT NULL
        );
        INSERT INTO schema_migrations (version, applied_at) VALUES (1, '2026-01-01T00:00:00+00:00');
        INSERT INTO consumed_approvals VALUES ('apr_old', 'task-old', 'digest-old', '2026-01-01T00:00:00+00:00');
        INSERT INTO schedules (
            schedule_id, account_id, title, timezone, interval_minutes,
            next_run_utc, status, run_count, created_at
        ) VALUES (
            'sch_old', 'owner', 'Legacy slot', 'UTC', 30,
            '2026-12-30T10:00:00+00:00', 'active', 0, '2026-01-01T00:00:00+00:00'
        );
        """
    )
    conn.commit()
    conn.close()
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(str(db_path) + suffix)
        if candidate.exists():
            candidate.unlink()
    shutil.copy2(schema_one, db_path)
    restarted = TestClient(create_app(cfg))
    headers = _pair(restarted)
    status = restarted.app.state.vayu.sqlite.migration_status()
    assert status["schema_version"] == 2
    assert status["applied_versions"] == [1, 2]
    notes = restarted.get("/notes", headers=headers).json()
    assert len(notes) == 1
    assert notes[0]["note_id"] == note["note_id"]
    assert notes[0]["content"] == "kept"
    task = restarted.get(f"/tasks/{pending['task_id']}", headers=headers).json()
    assert task["status"] == "awaiting_confirmation"
    with sqlite3.connect(db_path) as upgraded:
        approval = upgraded.execute(
            "SELECT task_id, payload_digest FROM consumed_approvals WHERE approval_id = 'apr_old'"
        ).fetchone()
        schedule = upgraded.execute(
            "SELECT title FROM schedules WHERE schedule_id = 'sch_old'"
        ).fetchone()
    assert approval == ("task-old", "digest-old")
    assert schedule == ("Legacy slot",)
    restored = tmp_path / "restored.db"
    shutil.copy2(schema_one, restored)
    rolled = SQLiteDurableStore(restored, Fernet(Fernet.generate_key()))
    assert rolled.migration_status()["applied_versions"] == [1, 2]
    with sqlite3.connect(restored) as recovered:
        kept = recovered.execute(
            "SELECT payload_digest FROM consumed_approvals WHERE approval_id = 'apr_old'"
        ).fetchone()
    assert kept == ("digest-old",)


def test_ce126_catalog_separates_license_quota_and_unverified_capability(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    catalog = {row["model_id"]: row for row in client.get("/owner/catalog", headers=owner).json()}
    local = catalog["vayu-local-rules-v1"]
    cloud = catalog["gpt-4o-mini"]
    for row in (local, cloud):
        assert row["model_id"]
        assert row["provider"]
        assert row["capabilities"]
        assert row["max_context_tokens"] > 0
        assert row["license"]
        assert row["quota"]
        assert "enabled" in row
    assert local["capability_verification"] == "local_rules"
    assert cloud["capability_verification"] == "unverified"
    assert "not independently verified" in cloud["license"]
    assert "sk-" not in client.get("/owner/catalog", headers=owner).text


def test_ce130_render_orchestrates_without_a_gpu_assumption():
    blueprint = (REPO / "render.yaml").read_text(encoding="utf-8")
    note = (REPO / "docs" / "deployment.md").read_text(encoding="utf-8")
    assert "vayu-engine" in blueprint
    assert "runtime: docker" in blueprint
    assert "gpu" not in blueprint.lower()
    assert "orchestrator" in note
    assert "names no GPU" in note
    assert "external provider" in note
