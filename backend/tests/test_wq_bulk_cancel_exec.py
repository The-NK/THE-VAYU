"""Mid-batch rename cancel and scoped undo checks for WQ-309 and WQ-310."""

from __future__ import annotations

import hashlib
import socket
import threading
import time

import httpx
import uvicorn
from cryptography.fernet import Fernet

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "K" * 36
USER_KEY = "L" * 36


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


def test_wq309_wq310_cancel_mid_batch_keeps_pending_file_and_undo_restores(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
    monkeypatch.setenv("VAYU_PAUSE_AFTER_BULK_ITEM", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    root = cfg.data_dir / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True, exist_ok=True)
    (root / "src").mkdir()
    (root / "dst").mkdir()
    (root / "src" / "a.txt").write_bytes(b"REN-A")
    (root / "src" / "b.txt").write_bytes(b"REN-B")
    engine = _LiveEngine(create_app(cfg))
    try:
        owner = engine.pair(OWNER_KEY)
        other = engine.pair(USER_KEY)
        preview = httpx.post(
            f"{engine.base}/files/bulk/preview",
            headers=owner,
            json={
                "operations": [
                    {"op": "rename", "source": "src/a.txt", "destination": "dst/a.txt"},
                    {"op": "rename", "source": "src/b.txt", "destination": "dst/b.txt"},
                ]
            },
            timeout=10,
        )
        assert preview.status_code == 200, preview.text
        body = preview.json()
        result: dict[str, object] = {}

        def execute() -> None:
            response = httpx.post(
                f"{engine.base}/files/bulk/execute",
                headers=owner,
                json={
                    "plan_id": body["plan_id"],
                    "approval_id": body["approval_id"],
                    "payload_hash": body["payload_hash"],
                },
                timeout=30,
            )
            result["status"] = response.status_code
            result["body"] = response.json()

        worker = threading.Thread(target=execute)
        worker.start()
        marker = root / ".vayu_stage" / "pause.marker"
        deadline = time.monotonic() + 10
        while not marker.exists():
            assert time.monotonic() < deadline
            time.sleep(0.02)
        foreign = httpx.post(
            f"{engine.base}/files/bulk/cancel",
            headers=other,
            json={"plan_id": body["plan_id"]},
            timeout=10,
        )
        assert foreign.status_code == 404
        cancelled = httpx.post(
            f"{engine.base}/files/bulk/cancel",
            headers=owner,
            json={"plan_id": body["plan_id"]},
            timeout=10,
        )
        assert cancelled.status_code == 200, cancelled.text
        assert cancelled.json()["cancelled"] is True
        assert cancelled.json()["in_progress"] is True
        worker.join(25)
        assert result["status"] == 200, result
        executed = result["body"]
        assert isinstance(executed, dict)
        assert executed["status"] == "cancelled"
        assert executed["moved_count"] == 1
        assert executed["pending_count"] == 1
        assert (root / "dst" / "a.txt").read_bytes() == b"REN-A"
        assert not (root / "src" / "a.txt").exists()
        assert (root / "src" / "b.txt").read_bytes() == b"REN-B"
        assert not (root / "dst" / "b.txt").exists()
        batch_id = executed["batch_id"]
    finally:
        engine.close()

    restarted = _LiveEngine(create_app(cfg))
    try:
        headers = restarted.pair(OWNER_KEY)
        preview_undo = httpx.post(
            f"{restarted.base}/files/bulk/rollback/preview",
            headers=headers,
            json={"batch_id": batch_id},
            timeout=10,
        )
        assert preview_undo.status_code == 200, preview_undo.text
        assert (root / "dst" / "a.txt").read_bytes() == b"REN-A"
        assert (root / "src" / "b.txt").read_bytes() == b"REN-B"
        undone = httpx.post(
            f"{restarted.base}/files/bulk/rollback",
            headers=headers,
            json={"batch_id": batch_id, "confirmed": True},
            timeout=10,
        )
        assert undone.status_code == 200, undone.text
        assert undone.json()["restored_count"] == 1
        assert (root / "src" / "a.txt").read_bytes() == b"REN-A"
        assert not (root / "dst" / "a.txt").exists()
        assert (root / "src" / "b.txt").read_bytes() == b"REN-B"
        assert not (root / "dst" / "b.txt").exists()
        again = httpx.post(
            f"{restarted.base}/files/bulk/rollback",
            headers=headers,
            json={"batch_id": batch_id, "confirmed": True},
            timeout=10,
        )
        assert again.status_code == 409
    finally:
        restarted.close()
