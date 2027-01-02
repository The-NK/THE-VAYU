"""Backend checks for research fixtures, file scope, and capability limits."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.vault import ENV_KEY_PREFIXES

OWNER_KEY = "V" * 36
SECRET = "tvly-ce-search-status-7721"


def _make(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, object, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _grant(app) -> Path:
    root = app.state.vayu.config.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _research(client: TestClient, headers: dict[str, str], fixture: str, query: str = "topic") -> dict:
    response = client.post(
        "/research/query",
        headers=headers,
        json={"query": query, "test_fixture": fixture, "force_refresh": True},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_ce024_unknown_provider_is_rejected(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    refused = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "not-a-provider", "label": "opaque", "secret_value": "sk-opaque-secret-9911"},
    )
    assert refused.status_code == 422
    assert "Unsupported provider" in refused.text
    assert "sk-opaque-secret-9911" not in refused.text
    listed = client.get("/owner/credentials", headers=owner).json()["items"]
    assert all(item.get("provider") != "not-a-provider" for item in listed)


def test_ce041_search_key_names_resolve_without_a_live_call(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    assert ENV_KEY_PREFIXES["TAVILY_API_KEY"] == "tavily"
    assert ENV_KEY_PREFIXES["BRAVE_API_KEY"] == "brave"
    providers = client.get("/research/providers", headers=owner).json()
    assert providers["general_web_search_enabled"] is False
    listed = {row["id"] for row in providers["providers"]}
    assert {"tavily", "brave"} <= listed
    status = {row["id"]: row for row in client.get("/providers/status", headers=owner).json()["providers"]}
    assert status["tavily"]["status"] == "not_configured"
    assert status["brave"]["status"] == "not_configured"
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "tavily", "label": "search", "secret_value": SECRET},
    )
    assert added.status_code == 200, added.text
    client.app.state.vayu.providers.sync_configured_from_vault(client.app.state.vayu.vault)
    checked = client.post("/providers/check", headers=owner, json={"provider": "tavily"}).json()
    assert checked["inference"] == "not_run"
    assert SECRET not in str(checked)
    assert SECRET not in client.get("/research/providers", headers=owner).text


def test_ce045_research_failures_stay_distinct(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    empty = _research(client, owner, "empty")
    limited = _research(client, owner, "quota_429")
    blocked = _research(client, owner, "blocked_403")
    conflict = _research(client, owner, "conflict", "Estimate study")
    markup = _research(client, owner, "xss", "Safe")
    assert empty["status"] == "insufficient_evidence"
    assert empty["answer"]["definitive"] is False
    assert limited["status"] in {"blocked", "rate_limited"}
    assert limited["answer"]["definitive"] is False
    assert blocked["status"] == "blocked"
    assert conflict["conflict_detected"] is True
    assert conflict["answer"]["definitive"] is False
    assert "<script>" not in markup["answer"]["text"].lower()
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "gemini", "label": "errors", "secret_value": "sk-ce-invalid-key-4401"},
    ).json()
    denied = client.post(
        f"/owner/credentials/{added['credential_id']}/test",
        headers=owner,
        json={"simulated_status": 401},
    ).json()
    assert denied["status"] == "invalid_credentials"
    assert "sk-ce-invalid-key-4401" not in str(denied)


def test_ce046_dated_sources_keep_publication_and_event_dates(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    dated = _research(client, owner, "dated_event", "event")
    fresh = _research(client, owner, "freshness_mix", "current latency")
    assert "2025-01-10" in dated["answer"]["text"]
    assert "2024-11-02" in dated["answer"]["text"]
    assert dated["answer"]["definitive"] is False or "not opened" in dated["answer"]["text"]
    assert "Recent Update" in (fresh["source_choice"] or "")
    assert "Old Archive" in (fresh["uncertainty_note"] or "")


def test_ce047_definition_conflict_does_not_force_consensus(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    result = _research(client, owner, "definition_conflict", "latency")
    blob = str(result["evidence"])
    assert result["conflict_detected"] is True
    assert result["answer"]["definitive"] is False
    assert "time to first byte" in blob
    assert "full page load" in blob
    assert "40" in blob and "180" in blob


def test_ce049_unverified_number_is_not_asserted(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    response = client.post(
        "/research/query",
        headers=owner,
        json={
            "query": "Quarterly report",
            "test_fixture": "wrong_number",
            "proposed_answer": "Reported latency was 999 ms.",
            "force_refresh": True,
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert "999" in result["answer"]["claim_verification"]["unverified_numbers"]
    assert result["answer"]["grounded"] is False
    assert result["answer"]["definitive"] is False


def test_ce051_capabilities_mark_unavailable_tools(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    caps = client.get("/capabilities", headers=owner).json()
    tools = {item["id"]: item for item in caps["tools"]}
    assert caps["omnipotent"] is False
    assert caps["production_verified"] is False
    assert tools["files.sandbox"]["status"] == "permission_required"
    assert tools["apps.messaging"]["status"] == "unavailable"
    assert tools["desktop.control"]["status"] == "unavailable"
    assert caps["feature_flags"]["messaging_send"] is False
    assert caps["cloud_tasks"]["inference"] == "not_run"


def test_ce055_unsupported_command_is_not_marked_complete(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    result = client.post(
        "/commands",
        headers=owner,
        json={"text": "Teleport the satellite", "mode": "agent"},
    ).json()
    assert result["status"] != "completed"
    assert "Unsupported" in (result.get("summary") or "")


def test_ce056_case_and_reserved_collisions_do_not_overwrite(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app)
    (root / "Keep.txt").write_text("KEEP", encoding="utf-8")
    (root / "Other.txt").write_text("OTHER", encoding="utf-8")
    (root / "ok.txt").write_text("OK", encoding="utf-8")
    (root / "nested").mkdir()
    (root / "nested" / "Keep.txt").write_text("NEST", encoding="utf-8")
    collision = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "Other.txt", "destination": "keep.txt"}]},
    ).json()
    reserved = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "ok.txt", "destination": "CON"}]},
    ).json()
    assert collision["ready_to_execute"] is False
    assert reserved["ready_to_execute"] is False
    assert (root / "Keep.txt").read_text(encoding="utf-8") == "KEEP"
    assert (root / "Other.txt").read_text(encoding="utf-8") == "OTHER"
    assert (root / "nested" / "Keep.txt").read_text(encoding="utf-8") == "NEST"
    assert (root / "ok.txt").read_text(encoding="utf-8") == "OK"


def test_ce057_symlink_and_traversal_stay_inside_the_grant(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app)
    (root / "ok.txt").write_text("OK", encoding="utf-8")
    outside = tmp_path / "outside.txt"
    outside.write_text("OUT", encoding="utf-8")
    os.symlink(outside, root / "link.txt")
    os.symlink(root, root / "loop")
    listed = client.get("/files/list", headers=owner).json()
    assert listed["skipped_symlinks"] >= 1
    assert all(item["relpath"] != "link.txt" for item in listed["items"])
    linked = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "link.txt", "destination": "moved.txt"}]},
    ).json()
    looped = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "loop", "destination": "loop2"}]},
    ).json()
    escaped = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"op": "rename", "source": "ok.txt", "destination": "../escape.txt"}]},
    ).json()
    assert linked["ready_to_execute"] is False
    assert looped["ready_to_execute"] is False
    assert escaped["ready_to_execute"] is False
    assert outside.read_text(encoding="utf-8") == "OUT"
    assert (root / "ok.txt").read_text(encoding="utf-8") == "OK"
    assert not (root.parent / "escape.txt").exists()


def test_ce058_mid_batch_denial_rolls_back_placed_files(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app)
    (root / "alpha.txt").write_text("ALPHA", encoding="utf-8")
    (root / "beta.txt").write_text("BETA", encoding="utf-8")
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "rename", "source": "alpha.txt", "destination": "one.txt"},
                {"op": "rename", "source": "beta.txt", "destination": "two.txt"},
            ]
        },
    ).json()
    real_link = os.link

    def deny_second(src, dst, **kwargs):
        if Path(dst).name == "two.txt":
            raise PermissionError("denied")
        return real_link(src, dst, **kwargs)

    monkeypatch.setattr("vayu_engine.tools.file_ops.os.link", deny_second)
    failed = client.post(
        "/files/bulk/execute",
        headers=owner,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert failed.status_code == 409
    assert failed.json()["detail"]["status"] == "rolled_back"
    assert (root / "alpha.txt").read_text(encoding="utf-8") == "ALPHA"
    assert (root / "beta.txt").read_text(encoding="utf-8") == "BETA"
    assert not (root / "one.txt").exists()
    assert not (root / "two.txt").exists()


def test_ce059_moved_files_keep_their_hashes(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app)
    (root / "small.txt").write_bytes(b"aa")
    (root / "big.txt").write_bytes(b"bbbb")
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "move", "source": "small.txt", "destination": "moved-small.txt"},
                {"op": "move", "source": "big.txt", "destination": "moved-big.txt"},
            ]
        },
    ).json()
    executed = client.post(
        "/files/bulk/execute",
        headers=owner,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert executed.status_code == 200, executed.text
    assert hashlib.sha256((root / "moved-small.txt").read_bytes()).hexdigest() == hashlib.sha256(b"aa").hexdigest()
    assert hashlib.sha256((root / "moved-big.txt").read_bytes()).hexdigest() == hashlib.sha256(b"bbbb").hexdigest()
    assert not (root / "small.txt").exists()
    assert not (root / "big.txt").exists()


def test_ce072_html_slides_are_labeled_and_pptx_creates_no_file(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    slides = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "slides_html",
            "relative_path": "ce072",
            "title": "Deck",
            "slides": [{"title": "Overview", "bullets": ["One supported point"]}],
        },
    )
    assert slides.status_code == 200, slides.text
    assert slides.json()["verified"] is True
    html = next(app.state.vayu.config.data_dir.rglob("ce072.html"))
    assert html.is_file()
    refused = client.post(
        "/artifacts/export",
        headers=owner,
        json={"format": "pptx", "relative_path": "ce072", "title": "Deck"},
    )
    assert refused.status_code == 422
    assert not list(app.state.vayu.config.data_dir.rglob("ce072.pptx"))


def test_ce124_preview_execute_and_rollback_restore_the_files(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    root = _grant(app)
    (root / "one.txt").write_text("ONE", encoding="utf-8")
    (root / "two.txt").write_text("TWO", encoding="utf-8")
    preview = client.post(
        "/files/bulk/preview",
        headers=owner,
        json={
            "operations": [
                {"op": "rename", "source": "one.txt", "destination": "uno.txt"},
                {"op": "move", "source": "two.txt", "destination": "dos.txt"},
            ]
        },
    ).json()
    assert preview["ready_to_execute"] is True
    assert (root / "one.txt").read_text(encoding="utf-8") == "ONE"
    executed = client.post(
        "/files/bulk/execute",
        headers=owner,
        json={
            "plan_id": preview["plan_id"],
            "approval_id": preview["approval_id"],
            "payload_hash": preview["payload_hash"],
        },
    )
    assert executed.status_code == 200, executed.text
    rolled = client.post(
        "/files/bulk/rollback",
        headers=owner,
        json={"batch_id": executed.json()["batch_id"], "confirmed": True},
    )
    assert rolled.status_code == 200, rolled.text
    assert (root / "one.txt").read_text(encoding="utf-8") == "ONE"
    assert (root / "two.txt").read_text(encoding="utf-8") == "TWO"
    assert not (root / "uno.txt").exists()
    assert not (root / "dos.txt").exists()
