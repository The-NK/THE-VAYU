"""Beast-Class backend acceptance tests (AT-216 through AT-278)."""

from __future__ import annotations

import hashlib
import json
import zlib
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.research.retrieval import extract_pdf_pages
from vayu_engine.tools.data_analysis import sanitize_spreadsheet_cell

OWNER_KEY = "O" * 36
USER_B_KEY = "B" * 36


def _make_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(
        env="development",
        data_dir=tmp_path / "data",
        encryption_key=Fernet.generate_key().decode("ascii"),
        cors_origins=("http://localhost:8080",),
    )
    app = create_app(cfg)
    return app, TestClient(app)


def _pair(client: TestClient, key: str) -> dict[str, str]:
    r = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_at227_source_pin_exclude_and_revision_history(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)
    res = client.post(
        "/research/query",
        headers=hdr,
        json={"query": "Estimate study", "test_fixture": "conflict"},
    ).json()
    rid = res["research_id"]
    src_a = res["evidence"][0]["source_id"]
    src_b = res["evidence"][1]["source_id"]

    rev2 = client.post(
        f"/research/{rid}/sources",
        headers=hdr,
        json={"pin_ids": [src_b], "exclude_ids": [src_a]},
    ).json()
    assert rev2["revision_id"] == 2
    assert "Source B" in rev2["answer"]["text"]
    assert [item["source_id"] for item in rev2["evidence"]] == [src_b]
    # Prior revision retained intact
    revs = app.state.vayu.research.revisions(rid, account_id="user_b")
    assert len(revs) == 2 and revs[0]["revision_id"] == 1


def test_at228_at229_option_comparison_incomplete_and_region_mismatch(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)
    comp = client.post(
        "/research/compare",
        headers=hdr,
        json={
            "region": "IN",
            "target_unit": "month",
            "options": [
                {"name": "Plan A", "price": 100, "fee": 10, "currency": "INR", "region": "IN", "unit": "month"},
                {"name": "Plan B", "price": None, "currency": "USD", "region": "US", "unit": "year"},
            ],
        },
    ).json()
    assert comp["conditional_only"] is True
    assert comp["unknowns"]
    assert comp["mismatches"]
    assert comp["side_effect"] == "none_advice_only"


def test_at230_mixed_script_preservation(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)
    owner = _pair(client, OWNER_KEY)
    assert (
        client.patch(
            "/permissions/files.sandbox",
            headers=owner,
            json={"granted": True, "account_id": "user_b"},
        ).status_code
        == 200
    )
    note = client.post(
        "/notes",
        headers=hdr,
        json={"title": "తెలుగు + English", "content": "Deploy v0.4.0 మరియు pytest check చేయండి."},
    ).json()
    fetched = client.get("/notes?q=pytest", headers=hdr).json()
    assert fetched[0]["note_id"] == note["note_id"]
    assert "మరియు" in fetched[0]["content"]


def test_at374_damaged_sqlite_restarts_with_a_valid_schema(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    damaged = data / "vayu_state.db"
    damaged.write_bytes(b"not a sqlite database")
    app, client = _make_client(tmp_path, monkeypatch)
    assert client.get("/health").status_code == 200
    assert app.state.vayu.sqlite.verify_integrity() is True
    assert app.state.vayu.sqlite.recovered_from_damage is True
    assert damaged.exists()
    assert any(path.name.startswith("vayu_state.db.damaged-") for path in data.iterdir())


def test_at360_unsupported_inspect_action_is_rejected_before_missing_project(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)
    missing = client.post(
        "/code/inspect",
        headers=hdr,
        json={"project_name": "demo", "action": "run"},
    )
    assert missing.status_code == 422


def test_at232_at236_quiz_plan_conflict_and_troubleshooting(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)

    quiz = client.post("/answer/assist", headers=hdr, json={"task": "quiz", "prompt": "HTTP caching"}).json()
    assert len(quiz["questions"]) == 2 and quiz["fabricated_citations"] is False

    conflict = client.post(
        "/answer/assist",
        headers=hdr,
        json={
            "task": "plan_conflict",
            "prompt": "Check schedule",
            "events": [
                {"title": "Standup", "when": "2026-12-30T09:00"},
                {"title": "Dentist", "when": "2026-12-30T09:00"},
            ],
        },
    ).json()
    assert conflict["has_conflict"] is True and conflict["writes_performed"] == 0

    ts = client.post(
        "/answer/assist",
        headers=hdr,
        json={"task": "troubleshoot", "prompt": "API failed", "error_text": "HTTP 401 unauthorized"},
    ).json()
    assert ts["probable_cause"] == "invalid_credentials"
    assert ts["requests_raw_secret"] is False
    assert "paste" in ts["next_step"].lower()

    denied = client.post(
        "/answer/assist",
        headers=hdr,
        json={"task": "troubleshoot", "prompt": "open failed", "error_text": "HTTP 403 permission denied by the OS"},
    ).json()
    assert denied["probable_cause"] == "permission_boundary"
    assert denied["requests_raw_secret"] is False


def test_at240_at241_at244_at245_safe_copy_pdf_image_formula_and_outlier(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)

    orig = app.state.vayu.tools.sandbox_for_account("user_b").workspace_dir / "orig.md"
    orig.write_text("# Original\nKeep untouched.", encoding="utf-8")
    rev = client.post(
        "/artifacts/revise",
        headers=hdr,
        json={"source_path": "orig.md", "target_path": "copy.md", "revised_content": "# Revised Copy"},
    ).json()
    assert rev["original_unchanged"] is True
    assert orig.read_text(encoding="utf-8") == "# Original\nKeep untouched."

    # Image-only PDF stream flagged unreadable instead of fabricated
    img_pdf = b"%PDF-1.4\n1 0 obj\n<< /Subtype /Image >>\nstream\n\x00\x01\x02\nendstream\nendobj\n%%EOF"
    parsed = extract_pdf_pages(img_pdf)
    assert parsed["unreadable_pages"] == [1] and parsed["pages"] == []

    content = zlib.compress(b"BT /F1 12 Tf <0102> Tj ET")
    cmap = zlib.compress(
        b"begincmap\n1 beginbfchar\n<01> <0044>\n<02> <0075>\nendbfchar\nendcmap\n"
    )
    hex_pdf = (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Page >>\nendobj\n"
        b"2 0 obj\n<< /Length "
        + str(len(content)).encode()
        + b" /Filter /FlateDecode >>\nstream\n"
        + content
        + b"\nendstream\nendobj\n"
        b"3 0 obj\n<< /Length "
        + str(len(cmap)).encode()
        + b" /Filter /FlateDecode >>\nstream\n"
        + cmap
        + b"\nendstream\nendobj\n%%EOF"
    )
    hex_parsed = extract_pdf_pages(hex_pdf)
    assert hex_parsed["pages"][0]["text"] == "Du"
    assert hex_parsed["pages"][0]["locator"] == "page_1"
    assert hex_parsed["page_count"] == 1

    # Formula injection neutralization
    assert sanitize_spreadsheet_cell("=HYPERLINK(\"https://evil\")").startswith("'")
    assert sanitize_spreadsheet_cell("+1+1").startswith("'")
    assert sanitize_spreadsheet_cell("@SUM(A1)").startswith("'")

    # Chart outlier preserved at zero baseline
    chart = client.post(
        "/data/chart",
        headers=hdr,
        json={"title": "Latency", "labels": ["A", "B", "C", "Spike"], "values": [10, 12, 11, 150], "unit": "ms"},
    ).json()
    assert "Spike" in chart["outliers"] and "Outlier" in chart["svg"]


def test_at258_at261_schedules_and_coalesced_notifications(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    hdr = _pair(client, USER_B_KEY)

    sch = client.post(
        "/schedules",
        headers=hdr,
        json={
            "title": "Daily sync",
            "timezone": "Asia/Kolkata",
            "interval_minutes": 60,
            "start_at_utc": "2026-12-30T04:00:00+00:00",
            "end_at_utc": "2026-12-30T05:30:00+00:00",
        },
    ).json()
    sid = sch["schedule_id"]

    t1 = client.post("/schedules/tick", headers=hdr, json={"now_utc": "2026-12-30T04:05:00+00:00"}).json()
    assert t1["count"] == 1
    # Same slot tick must NOT double fire
    t2 = client.post("/schedules/tick", headers=hdr, json={"now_utc": "2026-12-30T04:10:00+00:00"}).json()
    assert t2["count"] == 0
    # Cancel prevents future fires
    client.patch(f"/schedules/{sid}", headers=hdr, json={"status": "cancelled"})
    t3 = client.post("/schedules/tick", headers=hdr, json={"now_utc": "2026-12-30T05:05:00+00:00"}).json()
    assert t3["count"] == 0
    owner_hdr = _pair(client, OWNER_KEY)
    foreign = client.patch(f"/schedules/{sid}", headers=owner_hdr, json={"status": "paused"})
    missing = client.patch("/schedules/sch_missing", headers=owner_hdr, json={"status": "paused"})
    assert foreign.status_code == 404
    assert missing.status_code == 404
    assert foreign.json()["detail"] == missing.json()["detail"]
    assert client.get("/schedules", headers=hdr).json()[0]["status"] == "cancelled"

    # Notification coalescing (AT-261)
    n1 = client.post(
        "/notifications/emit", headers=hdr, json={"dedup_key": "net_503", "severity": "warn", "message": "503"}
    ).json()
    n2 = client.post(
        "/notifications/emit", headers=hdr, json={"dedup_key": "net_503", "severity": "warn", "message": "503"}
    ).json()
    assert n1["coalesced"] is False
    assert n2["coalesced"] is True and n2["count"] == 2


def test_at264_at266_sqlite_integrity_atomic_approval_and_backup(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    owner_hdr = _pair(client, OWNER_KEY)

    assert app.state.vayu.sqlite.verify_integrity() is True
    app.state.vayu.sqlite.consume_approval_atomic(approval_id="apr_1", task_id="tsk_1", payload_digest="abc")
    with pytest.raises(ValueError, match="approval_already_consumed"):
        app.state.vayu.sqlite.consume_approval_atomic(approval_id="apr_1", task_id="tsk_1", payload_digest="abc")

    # Encrypted backup & restore (zero secrets)
    client.post(
        "/schedules",
        headers=owner_hdr,
        json={"title": "Keep me", "timezone": "UTC", "interval_minutes": 30, "start_at_utc": "2026-12-30T10:00:00+00:00"},
    )
    backup = client.post("/state/backup", headers=owner_hdr).json()
    assert backup["contains_secrets"] is False
    assert OWNER_KEY not in json.dumps(backup)

    # Tampered SHA-256 rejected fail-closed
    bad_restore = client.post(
        "/state/restore", headers=owner_hdr, json={"backup_blob": backup["backup_blob"], "sha256": "0" * 64}
    )
    assert bad_restore.status_code == 422

    ok_restore = client.post(
        "/state/restore", headers=owner_hdr, json={"backup_blob": backup["backup_blob"], "sha256": backup["sha256"]}
    )
    assert ok_restore.status_code == 200 and ok_restore.json()["restored_schedules"] == 1


def test_at272_at276_version_handshake_and_owner_red_team(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    # Public version handshake
    v_ok = client.get("/version", headers={"X-Vayu-Client-Version": "0.3.0"}).json()
    assert v_ok["api_version"] == "0.4.0" and v_ok["compatible"] is True
    v_bad = client.get("/version", headers={"X-Vayu-Client-Version": "9.9.9"}).json()
    assert v_bad["compatible"] is False and v_bad["action_required"] == "upgrade_client"

    # Owner-only red-team for non-owner
    user_hdr = _pair(client, USER_B_KEY)
    for method, path, body in [
        ("GET", "/owner/credentials", None),
        ("POST", "/owner/credentials", {"provider": "tavily", "label": "k", "secret_value": "tvly-syn-key-123456"}),
        ("POST", "/state/backup", None),
        ("POST", "/state/restore", {"backup_blob": "xxxxxxxxxxxx"}),
        ("PATCH", "/owner/budget", {"monthly_limit_usd": 999}),
    ]:
        r = client.request(method, path, headers=user_hdr, json=body)
        assert r.status_code == 403, f"Expected 403 for {method} {path}, got {r.status_code}"


def test_at237_at238_at239_bulk_file_ops_collision_and_rollback(tmp_path, monkeypatch):
    app, client = _make_client(tmp_path, monkeypatch)
    user_hdr = _pair(client, USER_B_KEY)
    root = app.state.vayu.config.data_dir / "file_grants" / hashlib.sha256(b"user_b").hexdigest()
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "alpha.txt").write_text("ALPHA_CONTENT", encoding="utf-8")
    (root / "beta.txt").write_text("BETA_CONTENT", encoding="utf-8")
    (root / "existing.txt").write_text("KEEP_ME", encoding="utf-8")
    (root / "stay.txt").write_text("STAY_PUT", encoding="utf-8")
    (root / ".env").write_text("SECRET_SHOULD_NOT_BE_READ=1", encoding="utf-8")

    owner = _pair(client, OWNER_KEY)
    assert client.get("/files/list", headers=owner).json()["items"] == []

    # AT-237: metadata-only listing skips sensitive files
    listed = client.get("/files/list", headers=user_hdr).json()
    assert listed["metadata_only"] is True
    assert listed["skipped_sensitive"] >= 1
    names = [i["relpath"] for i in listed["items"]]
    assert "alpha.txt" in names and ".env" not in names

    # Traversal and sensitive target blocked in preview
    bad_prev = client.post(
        "/files/bulk/preview",
        headers=user_hdr,
        json={"operations": [{"op": "move", "source": "../escape.txt", "destination": "x.txt"}]},
    ).json()
    assert bad_prev["ready_to_execute"] is False
    assert any(c["code"] == "path_escape" for c in bad_prev["conflicts"])

    sens_prev = client.post(
        "/files/bulk/preview",
        headers=user_hdr,
        json={"operations": [{"op": "rename", "source": ".env", "destination": "env_copy.txt"}]},
    ).json()
    assert sens_prev["ready_to_execute"] is False
    assert any(c["code"] == "sensitive_file_blocked" for c in sens_prev["conflicts"])

    # AT-239: existing-file collision and duplicate destination blocked with zero mutation
    coll = client.post(
        "/files/bulk/preview",
        headers=user_hdr,
        json={
            "operations": [
                {"op": "rename", "source": "alpha.txt", "destination": "stay.txt"},
                {"op": "rename", "source": "beta.txt", "destination": "docs/dup.txt"},
                {"op": "rename", "source": "existing.txt", "destination": "docs/dup.txt"},
            ]
        },
    ).json()
    assert coll["ready_to_execute"] is False
    codes = {c["code"] for c in coll["conflicts"]}
    assert "destination_exists" in codes
    assert "duplicate_destination" in codes
    assert (root / "alpha.txt").read_text(encoding="utf-8") == "ALPHA_CONTENT"
    assert (root / "stay.txt").read_text(encoding="utf-8") == "STAY_PUT"

    # AT-238: valid swap + move preview -> tamper rejected -> execute -> single-use replay rejected -> rollback byte-exact
    prev = client.post(
        "/files/bulk/preview",
        headers=user_hdr,
        json={
            "operations": [
                {"op": "rename", "source": "alpha.txt", "destination": "beta.txt"},
                {"op": "rename", "source": "beta.txt", "destination": "alpha.txt"},
                {"op": "move", "source": "existing.txt", "destination": "docs/archived.txt"},
            ]
        },
    ).json()
    assert prev["ready_to_execute"] is True and prev["requires_approval"] is True

    # Tampered payload_hash rejected (409)
    tampered = client.post(
        "/files/bulk/execute",
        headers=user_hdr,
        json={"plan_id": prev["plan_id"], "approval_id": prev["approval_id"], "payload_hash": "0" * 64},
    )
    assert tampered.status_code == 409

    # Execute with exact preview hash
    exec_r = client.post(
        "/files/bulk/execute",
        headers=user_hdr,
        json={"plan_id": prev["plan_id"], "approval_id": prev["approval_id"], "payload_hash": prev["payload_hash"]},
    )
    assert exec_r.status_code == 200
    batch_id = exec_r.json()["batch_id"]
    assert (root / "beta.txt").read_text(encoding="utf-8") == "ALPHA_CONTENT"
    assert (root / "alpha.txt").read_text(encoding="utf-8") == "BETA_CONTENT"
    assert (root / "docs/archived.txt").read_text(encoding="utf-8") == "KEEP_ME"
    assert not (root / "existing.txt").exists()

    # Single-use replay rejected
    assert (
        client.post(
            "/files/bulk/execute",
            headers=user_hdr,
            json={"plan_id": prev["plan_id"], "approval_id": prev["approval_id"], "payload_hash": prev["payload_hash"]},
        ).status_code
        == 409
    )

    # Rollback restores exact original state
    rb = client.post(
        "/files/bulk/rollback",
        headers=user_hdr,
        json={"batch_id": batch_id, "confirmed": True},
    )
    assert rb.status_code == 200 and rb.json()["status"] == "rolled_back"
    assert (root / "alpha.txt").read_text(encoding="utf-8") == "ALPHA_CONTENT"
    assert (root / "beta.txt").read_text(encoding="utf-8") == "BETA_CONTENT"
    assert (root / "existing.txt").read_text(encoding="utf-8") == "KEEP_ME"
    assert not (root / "docs/archived.txt").exists()



def test_nvidia_discovery_requires_fresh_owner(tmp_path, monkeypatch):
    import os

    for name in list(os.environ):
        if name.startswith("NVIDIA_API_KEY"):
            monkeypatch.delenv(name)
    app, client = _make_client(tmp_path, monkeypatch)
    route = "/owner/catalog/nvidia/discover"
    member = _pair(client, USER_B_KEY)
    assert client.post(route, headers=member).status_code == 403
    owner = _pair(client, OWNER_KEY)
    assert client.post(route, headers=owner).json() == {"status": "unconfigured", "models": []}
    app.state.expire_reauth(owner["Authorization"])
    assert client.post(route, headers=owner).status_code == 403


@pytest.mark.parametrize("version", ["0.0.1", "9.9.9", "", "0.3.0,0.4.0"])
def test_incompatible_protocol_cannot_dispatch(tmp_path, monkeypatch, version):
    from starlette.websockets import WebSocketDisconnect

    _, client = _make_client(tmp_path, monkeypatch)
    auth = _pair(client, OWNER_KEY)
    headers = {**auth, "X-Vayu-Client-Version": version}
    assert client.get("/version", headers=headers).json()["compatible"] is False
    assert client.post("/pair", headers=headers).status_code == 426
    for path, payload in [
        ("/commands", {"mode": "agent", "text": "List events"}),
        ("/notes", {"title": "incompatible"}),
    ]:
        response = client.post(path, headers=headers, json=payload)
        assert response.status_code == 426
        assert response.json()["detail"] == "upgrade_client"
    with pytest.raises(WebSocketDisconnect) as exc, client.websocket_connect("/ws/tasks", headers=headers):
        pytest.fail("incompatible websocket accepted")
    assert exc.value.code == 4426
    for path in ["/notes", "/tasks"]:
        assert client.get(path, headers=auth).json() == []


@pytest.mark.parametrize("version", ["0.1.0", "0.2.0", "0.3.0", "0.4.0"])
def test_compatible_protocol_can_pair(tmp_path, monkeypatch, version):
    _, client = _make_client(tmp_path, monkeypatch)
    headers = {"X-Vayu-Client-Version": version, "Authorization": f"Bearer {OWNER_KEY}"}
    assert client.get("/version", headers=headers).json()["compatible"] is True
    assert client.post("/pair", headers=headers).status_code == 200
    assert client.post("/pair", headers=[*headers.items(), ("X-Vayu-Client-Version", version)]).status_code == 426


def test_revocation_blocks_pending_code_and_task_stream(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    with client:
        admin = _pair(client, OWNER_KEY)
        issuer = _pair(client, OWNER_KEY)
        device = client.get("/session/me", headers=issuer).json()["device_id"]
        code = client.post("/pairing/challenge", headers=issuer, json={}).json()["code"]
        with client.websocket_connect("/ws/tasks", headers=issuer) as ws:
            assert client.delete(f"/devices/{device}", headers=admin).status_code == 200
            rejected = client.post("/pairing/redeem", json={"code": code, "platform": "android"})
            assert rejected.status_code == 401
            assert rejected.json()["detail"] == "issuer_inactive"
            payload = {"text": "List events", "mode": "plan"}
            assert client.post("/commands", headers=admin, json=payload).status_code == 200
            assert ws.receive() == {"type": "websocket.close", "code": 4401, "reason": "session_expired"}


def test_tester_android_code_session(tmp_path, monkeypatch):
    _, client = _make_client(tmp_path, monkeypatch)
    tester = _pair(client, USER_B_KEY)
    code = client.post("/pairing/challenge", headers=tester, json={}).json()["code"]
    body = {"code": code, "account_id": "user_b", "platform": "android", "device_name": "Vayu Android"}
    result = client.post("/pairing/redeem", json=body).json()
    assert result["role"] == "user"
    auth = {"Authorization": "Bearer " + result["token"]}
    assert client.get("/owner/credentials", headers=auth).status_code == 403
    assert client.post("/pairing/redeem", json=body).status_code == 409
    assert client.delete("/devices/" + result["device_id"], headers=tester).status_code == 200
    assert client.get("/tasks", headers=auth).status_code == 401
