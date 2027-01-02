"""Bulk copy, destination-deny recovery, and fixture provider routing checks."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "C" * 36


def _files(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = cfg.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    (root / "src").mkdir()
    (root / "dst").mkdir()
    (root / "src" / "a.txt").write_bytes(b"MOVE-A")
    (root / "src" / "b.txt").write_bytes(b"COPY-B")
    (root / "src" / "c.txt").write_bytes(b"COPY-C")
    return client, owner, root


def _approve(client, headers, preview):
    return client.post(
        "/files/bulk/execute",
        headers=headers,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )


def _deny_write(path: Path) -> str | None:
    if os.name == "nt":
        who = subprocess.run(["whoami"], check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run(
            ["icacls", str(path), "/deny", f"{who}:(WD,AD)"],
            check=True,
            capture_output=True,
            text=True,
        )
        return who
    path.chmod(0o555)
    return None


def _allow_write(path: Path, who: str | None) -> None:
    if os.name == "nt" and who:
        subprocess.run(
            ["icacls", str(path), "/remove:d", who],
            check=True,
            capture_output=True,
            text=True,
        )
        return
    path.chmod(0o755)


def test_wq314_move_and_copy_preview_changes_no_file(tmp_path, monkeypatch):
    client, owner, root = _files(tmp_path, monkeypatch)
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "move", "source": "src/a.txt", "destination": "dst/a.txt"},
                {"op": "copy", "source": "src/b.txt", "destination": "dst/b.txt"},
            ]
        },
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["ready_to_execute"] is True
    assert body["requires_approval"] is True
    assert {item["op"] for item in body["items"]} == {"move", "copy"}
    assert (root / "src" / "a.txt").read_bytes() == b"MOVE-A"
    assert (root / "src" / "b.txt").read_bytes() == b"COPY-B"
    assert not (root / "dst" / "a.txt").exists()
    assert not (root / "dst" / "b.txt").exists()


def test_wq313_move_hashes_then_copy_keeps_the_source(tmp_path, monkeypatch):
    client, owner, root = _files(tmp_path, monkeypatch)
    moved_preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "move", "source": "src/a.txt", "destination": "dst/a.txt"}]},
    ).json()
    moved = _approve(client, owner, moved_preview)
    assert moved.status_code == 200, moved.text
    assert moved.json()["status"] == "completed"
    assert hashlib.sha256((root / "dst" / "a.txt").read_bytes()).hexdigest() == hashlib.sha256(b"MOVE-A").hexdigest()
    assert not (root / "src" / "a.txt").exists()
    copied_preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "copy", "source": "src/b.txt", "destination": "dst/b.txt"},
                {"op": "copy", "source": "src/c.txt", "destination": "dst/c.txt"},
            ]
        },
    ).json()
    copied = _approve(client, owner, copied_preview)
    assert copied.status_code == 200, copied.text
    assert copied.json()["copied_count"] == 2
    assert (root / "src" / "b.txt").read_bytes() == b"COPY-B"
    assert (root / "src" / "c.txt").read_bytes() == b"COPY-C"
    assert (root / "dst" / "b.txt").read_bytes() == b"COPY-B"
    assert (root / "dst" / "c.txt").read_bytes() == b"COPY-C"
    assert hashlib.sha256((root / "dst" / "b.txt").read_bytes()).hexdigest() == hashlib.sha256(
        (root / "src" / "b.txt").read_bytes()
    ).hexdigest()


def test_wq315_wq319_denied_destination_stops_then_a_fresh_move_succeeds(tmp_path, monkeypatch):
    client, owner, root = _files(tmp_path, monkeypatch)
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "move", "source": "src/a.txt", "destination": "dst/a.txt"},
                {"op": "move", "source": "src/b.txt", "destination": "dst/b.txt"},
            ]
        },
    ).json()
    who = _deny_write(root / "dst")
    try:
        blocked = _approve(client, owner, preview)
        assert blocked.status_code == 409, blocked.text
        detail = blocked.json()["detail"]
        assert detail["status"] == "rolled_back"
        assert detail["placed"] == 0
        assert detail["staged"] == 2
        assert (root / "src" / "a.txt").read_bytes() == b"MOVE-A"
        assert (root / "src" / "b.txt").read_bytes() == b"COPY-B"
        assert not (root / "dst" / "a.txt").exists()
        assert not (root / "dst" / "b.txt").exists()
    finally:
        _allow_write(root / "dst", who)
    fresh = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "move", "source": "src/a.txt", "destination": "dst/a.txt"},
                {"op": "move", "source": "src/b.txt", "destination": "dst/b.txt"},
            ]
        },
    )
    assert fresh.status_code == 200, fresh.text
    moved = _approve(client, owner, fresh.json())
    assert moved.status_code == 200, moved.text
    assert (root / "dst" / "a.txt").read_bytes() == b"MOVE-A"
    assert (root / "dst" / "b.txt").read_bytes() == b"COPY-B"
    assert not (root / "src" / "a.txt").exists()
    assert not (root / "src" / "b.txt").exists()


def _route_client(tmp_path: Path, monkeypatch) -> TestClient:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    client = TestClient(
        create_app(VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii")))
    )
    client.headers["Authorization"] = (
        "Bearer " + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    return client


def test_wq353_routes_stay_compatible_and_inspectable(tmp_path, monkeypatch):
    client = _route_client(tmp_path, monkeypatch)
    started = time.perf_counter()
    fast = client.post("/providers/route", json={"text": "Name one primary color."}).json()
    tools = client.post(
        "/providers/route",
        json={"text": "calculate 6 * 7", "require_tools": True},
    ).json()
    reasoning = client.post(
        "/providers/route",
        json={"text": "Prove the concurrency theorem and review the code."},
    ).json()
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert fast["workflow"] == "answer"
    assert fast["model_id"] == "vayu-local-rules-v1"
    assert fast["request_id"]
    assert tools["workflow"] == "tools"
    assert tools["model_id"] == "vayu-local-rules-v1"
    assert tools["tool_chain"] == ["calculator"]
    assert reasoning["workflow"] == "critical"
    assert reasoning["model_id"] is None
    assert reasoning["model"]["error"] == "no_critical_model"
    assert reasoning["fallback_used"] is False
    usage = client.get("/owner/usage").json()
    assert usage["estimated_spend_usd"] == 0
    assert usage["request_count"] == 0
    assert elapsed_ms >= 0


def test_wq355_wq359_timeout_falls_back_and_the_next_route_stays_local(tmp_path, monkeypatch):
    client = _route_client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        json={"provider": "gemini", "label": "fallback", "secret_value": "gm-route-fixture-0001"},
    )
    assert added.status_code == 200, added.text
    fallback = client.post(
        "/providers/retry",
        json={"preferred_model": "gemini-2.5-flash", "simulated_status": 504, "expression": "2 + 2"},
    ).json()
    assert fallback["ok"] is True
    assert fallback["fallback_used"] is True
    assert fallback["fallback_model"] == "vayu-local-rules-v1"
    assert fallback["paid_called"] is False
    assert fallback["result"] == "4"
    assert fallback["attempts"] == 2
    again = client.post("/providers/route", json={"text": "Name one primary color."}).json()
    assert again["model_id"] == "vayu-local-rules-v1"
    assert again["request_id"]
    usage = client.get("/owner/usage").json()
    assert usage["estimated_spend_usd"] == 0
    assert usage["budget"]["paid_fallback_authorized"] is False


def test_wq317_wq318_crash_after_copy_stage_recovers_without_changing_files(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    key = Fernet.generate_key().decode("ascii")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=key)
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = cfg.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    (root / "src").mkdir()
    (root / "dst").mkdir()
    (root / "src" / "b.txt").write_bytes(b"COPY-B")
    (root / "keep.txt").write_bytes(b"KEEP")
    script = tmp_path / "crash_copy.py"
    script.write_text(
        "import os, sys\n"
        "from pathlib import Path\n"
        "from cryptography.fernet import Fernet\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from vayu_engine.tools.file_ops import BulkFileOperationManager\n"
        "os.environ['VAYU_CRASH_AFTER_COPY_STAGE'] = '1'\n"
        "manager = BulkFileOperationManager(Fernet(sys.argv[3].encode('ascii')))\n"
        "root = Path(sys.argv[2])\n"
        "plan = manager.preview_bulk(\n"
        "    root,\n"
        "    account_id='owner',\n"
        "    operations=[{'op': 'copy', 'source': 'src/b.txt', 'destination': 'dst/b.txt'}],\n"
        ")\n"
        "manager.execute_bulk(\n"
        "    root,\n"
        "    account_id='owner',\n"
        "    plan_id=plan['plan_id'],\n"
        "    approval_id=plan['approval_id'],\n"
        "    expected_payload_hash=plan['payload_hash'],\n"
        ")\n",
        encoding="utf-8",
    )
    crashed = subprocess.run(
        [
            sys.executable,
            str(script),
            str(Path(__file__).resolve().parents[1]),
            str(root),
            key,
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert crashed.returncode == 41, crashed.stderr
    assert (root / "src" / "b.txt").read_bytes() == b"COPY-B"
    assert (root / "keep.txt").read_bytes() == b"KEEP"
    assert not (root / "dst" / "b.txt").exists()
    restarted = TestClient(create_app(cfg))
    headers = {
        "Authorization": "Bearer "
        + restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    recovered = restarted.post("/files/bulk/recover", headers=headers)
    assert recovered.status_code == 200, recovered.text
    assert recovered.json()["restored_count"] == 1
    again = restarted.post("/files/bulk/recover", headers=headers)
    assert again.status_code == 200, again.text
    assert again.json()["restored_count"] == 0
    assert (root / "src" / "b.txt").read_bytes() == b"COPY-B"
    assert (root / "keep.txt").read_bytes() == b"KEEP"
    assert not (root / "dst" / "b.txt").exists()
    fresh = restarted.post(
        "/files/bulk/preview",
        headers=headers,
        json={"operations": [{"op": "copy", "source": "src/b.txt", "destination": "dst/b.txt"}]},
    )
    assert fresh.status_code == 200, fresh.text
    copied = _approve(restarted, headers, fresh.json())
    assert copied.status_code == 200, copied.text
    assert (root / "src" / "b.txt").read_bytes() == b"COPY-B"
    assert (root / "dst" / "b.txt").read_bytes() == b"COPY-B"


def test_wq356_paid_fallback_without_permission_is_blocked(tmp_path, monkeypatch):
    client = _route_client(tmp_path, monkeypatch)
    added = client.post(
        "/owner/credentials",
        json={
            "provider": "openai",
            "label": "paid",
            "secret_value": "sk-route-openai-2201",
            "models": ["gpt-4o-mini"],
        },
    )
    assert added.status_code == 200, added.text
    enabled = client.patch("/owner/catalog/gpt-4o-mini", json={"enabled": True})
    assert enabled.status_code == 200, enabled.text
    before = client.get("/owner/usage").json()
    denied = client.post("/providers/paid-dispatch", json={"model_id": "gpt-4o-mini", "tokens": 1000})
    assert denied.status_code == 200, denied.text
    assert denied.json()["denied"] is True
    assert denied.json()["paid_called"] is False
    assert denied.json()["started"] is False
    after = client.get("/owner/usage").json()
    assert after["estimated_spend_usd"] == before["estimated_spend_usd"]
    assert after["request_count"] == before["request_count"]
    assert after["budget"]["paid_fallback_authorized"] is False
