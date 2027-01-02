"""Local workflow checks for expense export, note summary, and file rollback."""

from __future__ import annotations

import hashlib
import io
import zipfile
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "J" * 36
USER_B_KEY = "K" * 36
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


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


def _grant(client: TestClient, headers: dict[str, str]) -> None:
    granted = client.patch("/permissions/files.sandbox", headers=headers, json={"granted": True})
    assert granted.status_code == 200, granted.text


def _sheet_values(blob: bytes) -> dict[str, str]:
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        root = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    values: dict[str, str] = {}
    for cell in root.findall(".//m:c", NS):
        ref = cell.get("r") or ""
        cached = cell.find("m:v", NS)
        inline = cell.find("m:is/m:t", NS)
        if cached is not None and cached.text is not None:
            values[ref] = cached.text
        elif inline is not None and inline.text is not None:
            values[ref] = inline.text
    return values


def test_exec326_expense_csv_workbook_totals_match_independent_sum(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    csv_text = "category,amount\ntravel,10.50\nfood,4.25\ntravel,2.25\nfood,1.00\n"
    analysis = client.post(
        "/data/analyze",
        headers=headers,
        json={"content": csv_text, "group_by": "category", "value_col": "amount"},
    )
    assert analysis.status_code == 200, analysis.text
    grouped = analysis.json()["grouped_totals"]
    independent = {"food": Decimal("5.25"), "travel": Decimal("12.75")}
    assert {key: Decimal(value) for key, value in grouped.items()} == independent
    exported = client.post(
        "/artifacts/export",
        headers=headers,
        json={
            "format": "xlsx",
            "relative_path": "out/expenses",
            "headers": ["category", "amount"],
            "rows": [[key, grouped[key]] for key in sorted(grouped)],
        },
    )
    assert exported.status_code == 200, exported.text
    assert exported.json()["verified"] is True
    blob = client.get(
        "/artifacts/download",
        headers=headers,
        params={"path": exported.json()["path"]},
    )
    assert blob.status_code == 200
    values = _sheet_values(blob.content)
    workbook_total = Decimal(values["B4"])
    assert workbook_total == sum(independent.values(), Decimal(0))
    assert Decimal(values["B2"]) + Decimal(values["B3"]) == workbook_total


def test_exec328_saved_summary_leaves_source_notes_unchanged(tmp_path, monkeypatch):
    _, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, OWNER_KEY)
    _grant(client, headers)
    first = client.post(
        "/notes",
        headers=headers,
        json={"title": "Lab", "content": "Sample A stayed sealed."},
    ).json()
    second = client.post(
        "/notes",
        headers=headers,
        json={"title": "Field", "content": "Sample B stayed sealed."},
    ).json()
    before = {
        first["note_id"]: (first["content"], first["revision"]),
        second["note_id"]: (second["content"], second["revision"]),
    }
    task = client.post(
        "/commands",
        headers=headers,
        json={
            "text": f"summarize notes {first['note_id']} and {second['note_id']} and save",
            "mode": "agent",
        },
    )
    assert task.status_code == 200, task.text
    body = task.json()
    if body["status"] == "awaiting_confirmation":
        confirmed = client.post(
            f"/tasks/{body['task_id']}/confirm",
            headers=headers,
            json={
                "approved": True,
                "approval_id": body["approval_id"],
                "plan_version": body["plan_version"],
                "approval_digest": body["approval_digest"],
            },
        )
        assert confirmed.status_code == 200, confirmed.text
        body = confirmed.json()
    assert body["status"] == "completed", body
    notes = client.get("/notes", headers=headers).json()
    saved = [note for note in notes if note["title"] == "Summary of selected notes"]
    assert len(saved) == 1
    assert first["note_id"] in saved[0]["content"]
    assert second["note_id"] in saved[0]["content"]
    assert "Sample A stayed sealed." in saved[0]["content"]
    assert "Sample B stayed sealed." in saved[0]["content"]
    for note_id, (content, revision) in before.items():
        current = client.get(f"/notes/{note_id}", headers=headers).json()
        assert current["content"] == content
        assert current["revision"] == revision


def test_exec329_rename_then_rollback_restores_names_and_hashes(tmp_path, monkeypatch):
    app, client = _make(tmp_path, monkeypatch)
    headers = _pair(client, USER_B_KEY)
    root = app.state.vayu.config.data_dir / "file_grants" / hashlib.sha256(b"user_b").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    files = {"one.txt": b"ONE", "two.txt": b"TWO", "three.txt": b"THREE"}
    for name, data in files.items():
        (root / name).write_bytes(data)
    before = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    preview = client.post(
        "/files/bulk/preview",
        headers=headers,
        json={
            "operations": [
                {"op": "rename", "source": "one.txt", "destination": "uno.txt"},
                {"op": "rename", "source": "two.txt", "destination": "dos.txt"},
                {"op": "rename", "source": "three.txt", "destination": "tres.txt"},
            ]
        },
    )
    assert preview.status_code == 200, preview.text
    plan = preview.json()
    assert plan["ready_to_execute"] is True
    assert (root / "one.txt").read_bytes() == b"ONE"
    executed = client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": plan["plan_id"],
            "approval_id": plan["approval_id"],
            "payload_hash": plan["payload_hash"],
        },
    )
    assert executed.status_code == 200, executed.text
    batch_id = executed.json()["batch_id"]
    assert batch_id
    assert not (root / "one.txt").exists()
    assert hashlib.sha256((root / "uno.txt").read_bytes()).hexdigest() == before["one.txt"]
    rolled = client.post(
        "/files/bulk/rollback",
        headers=headers,
        json={"batch_id": batch_id, "confirmed": True},
    )
    assert rolled.status_code == 200, rolled.text
    for name, digest in before.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest
    assert not (root / "uno.txt").exists()
    assert not (root / "dos.txt").exists()
    assert not (root / "tres.txt").exists()
