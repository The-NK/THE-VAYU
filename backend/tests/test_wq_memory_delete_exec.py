"""Memory deletion preview conflict, stop, and resume checks for WQ-299 and WQ-301 through WQ-303."""

from __future__ import annotations

import socket
import threading
import time
from pathlib import Path

import httpx
import uvicorn
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "R" * 36
USER_KEY = "S" * 36


def _client(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, TestClient, dict[str, str], dict[str, str]]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    owner = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    }
    other = {
        "Authorization": "Bearer "
        + client.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    }
    return cfg, client, owner, other


def _save(client: TestClient, headers: dict[str, str], key: str, value: str) -> None:
    saved = client.post(
        "/memory/preferences",
        headers=headers,
        json={"key": key, "value": value, "purpose": "answer_tone"},
    )
    assert saved.status_code == 200, saved.text


def _values(client: TestClient, headers: dict[str, str]) -> dict[str, str]:
    body = client.get("/memory", headers=headers).json()
    return {item["key"]: item["value"] for item in body["preferences"]}


class _LiveEngine:
    def __init__(self, app):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=self.port, log_level="error")
        )
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.thread.start()
        deadline = time.monotonic() + 10
        while not self.server.started:
            assert self.thread.is_alive()
            assert time.monotonic() < deadline
            time.sleep(0.02)
        self.base = f"http://127.0.0.1:{self.port}"

    def close(self) -> None:
        self.server.should_exit = True
        self.thread.join(10)

    def pair(self, key: str) -> dict[str, str]:
        response = httpx.post(
            f"{self.base}/pair",
            headers={"Authorization": f"Bearer {key}"},
            timeout=10,
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['token']}"}


def test_wq299_concurrent_edit_after_deletion_preview_asks_again(tmp_path, monkeypatch):
    _cfg, client, owner, other = _client(tmp_path, monkeypatch)
    _save(client, owner, "tone", "plain")
    _save(client, owner, "detail", "short")
    preview = client.post(
        "/memory/preview",
        headers=owner,
        json={"key": "tone", "action": "delete"},
    )
    assert preview.status_code == 200, preview.text
    preview_id = preview.json()["preview_id"]
    assert preview_id
    assert preview.json()["current_value"] == "plain"
    changed = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "tone", "value": "formal", "purpose": "answer_tone"},
    )
    assert changed.status_code == 200, changed.text
    refused = client.post("/memory/delete/execute", headers=owner, json={"preview_id": preview_id})
    assert refused.status_code == 409, refused.text
    detail = refused.json()["detail"]
    assert detail["error"] == "consequence_changed"
    assert detail["ask_again"] is True
    assert detail["current_value"] == "formal"
    assert detail["deleted"] is False
    assert _values(client, owner) == {"tone": "formal", "detail": "short"}
    hidden = client.post("/memory/delete/execute", headers=other, json={"preview_id": preview_id})
    assert hidden.status_code == 404
    assert _values(client, other) == {}


def test_wq303_fresh_preview_after_the_conflict_deletes_only_the_selected_entry(tmp_path, monkeypatch):
    _cfg, client, owner, _other = _client(tmp_path, monkeypatch)
    _save(client, owner, "tone", "plain")
    _save(client, owner, "detail", "short")
    first = client.post("/memory/preview", headers=owner, json={"key": "tone", "action": "delete"})
    client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "tone", "value": "formal", "purpose": "answer_tone"},
    )
    refused = client.post(
        "/memory/delete/execute",
        headers=owner,
        json={"preview_id": first.json()["preview_id"]},
    )
    assert refused.status_code == 409
    fresh = client.post("/memory/preview", headers=owner, json={"key": "tone", "action": "delete"})
    assert fresh.json()["current_value"] == "formal"
    deleted = client.post(
        "/memory/delete/execute",
        headers=owner,
        json={"preview_id": fresh.json()["preview_id"]},
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted"] is True
    assert deleted.json()["completed_atomically"] is True
    assert _values(client, owner) == {"detail": "short"}
    disabled = client.patch("/memory/settings", headers=owner, json={"enabled": False})
    assert disabled.status_code == 200
    blocked = client.post(
        "/memory/preferences",
        headers=owner,
        json={"key": "extra", "value": "no", "purpose": "blocked"},
    )
    assert blocked.status_code == 403
    assert _values(client, owner) == {"detail": "short"}


def test_wq301_wq302_stop_during_delete_reports_the_unfinished_result(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    monkeypatch.setenv("VAYU_PAUSE_AFTER_MEMORY_PREPARE", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_1", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    engine = _LiveEngine(create_app(cfg))
    preview_id = ""
    try:
        owner = engine.pair(OWNER_KEY)
        other = engine.pair(USER_KEY)
        saved = httpx.post(
            f"{engine.base}/memory/preferences",
            headers=owner,
            json={"key": "tone", "value": "plain", "purpose": "answer_tone"},
            timeout=10,
        )
        assert saved.status_code == 200, saved.text
        preview = httpx.post(
            f"{engine.base}/memory/preview",
            headers=owner,
            json={"key": "tone", "action": "delete"},
            timeout=10,
        )
        assert preview.status_code == 200, preview.text
        preview_id = preview.json()["preview_id"]
        result: dict[str, object] = {}

        def _execute() -> None:
            response = httpx.post(
                f"{engine.base}/memory/delete/execute",
                headers=owner,
                json={"preview_id": preview_id},
                timeout=30,
            )
            result["status"] = response.status_code
            result["body"] = response.json()

        worker = threading.Thread(target=_execute)
        worker.start()
        marker = cfg.data_dir / "memory_delete.pause"
        deadline = time.monotonic() + 10
        while not marker.exists():
            assert worker.is_alive()
            assert time.monotonic() < deadline
            time.sleep(0.02)
        denied = httpx.post(
            f"{engine.base}/memory/delete/{preview_id}/cancel",
            headers=other,
            timeout=10,
        )
        assert denied.status_code == 404
        cancelled = httpx.post(
            f"{engine.base}/memory/delete/{preview_id}/cancel",
            headers=owner,
            timeout=10,
        )
        assert cancelled.status_code == 200, cancelled.text
        assert cancelled.json()["cancelled"] is True
        assert cancelled.json()["deleted"] is False
        worker.join(15)
        assert result["status"] == 200
        body = result["body"]
        assert isinstance(body, dict)
        assert body["status"] == "cancelled"
        assert body["deleted"] is False
        assert body["completed_atomically"] is False
        kept = httpx.get(f"{engine.base}/memory", headers=owner, timeout=10).json()
        assert any(item["key"] == "tone" and item["value"] == "plain" for item in kept["preferences"])
    finally:
        engine.close()

    monkeypatch.delenv("VAYU_PAUSE_AFTER_MEMORY_PREPARE", raising=False)
    restarted = TestClient(create_app(cfg))
    token = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    resumed = restarted.post(f"/memory/delete/{preview_id}/resume", headers=headers)
    assert resumed.status_code == 200, resumed.text
    report = resumed.json()
    assert report["assumed"] is False
    assert report["present"] is True
    assert report["completed_atomically"] is False
    assert report["deleted"] is False
    assert report["status"] == "cancelled"
    kept = restarted.get("/memory", headers=headers).json()
    assert any(item["key"] == "tone" and item["value"] == "plain" for item in kept["preferences"])
    other_token = restarted.post("/pair", headers={"Authorization": f"Bearer {USER_KEY}"}).json()["token"]
    hidden = restarted.post(
        f"/memory/delete/{preview_id}/resume",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert hidden.status_code == 404
