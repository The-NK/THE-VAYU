"""An altered recovery record is rejected and the untouched plan stays usable."""

from __future__ import annotations

import json
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "c" * 36
USER_B_KEY = "d" * 36


def _make(tmp_path: Path, monkeypatch, key: str):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=key)
    return cfg, TestClient(create_app(cfg))


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ax244_altered_recovery_record_keeps_the_untouched_plan(tmp_path, monkeypatch):
    key = Fernet.generate_key().decode("ascii")
    cfg, client = _make(tmp_path, monkeypatch, key)
    owner = _pair(client)
    granted = client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    assert granted.status_code == 200, granted.text
    note = client.post(
        "/notes",
        headers=owner,
        json={"title": "Keep", "content": "unrelated progress"},
    )
    assert note.status_code == 200, note.text
    planned = client.post(
        "/commands",
        headers=owner,
        json={"text": "Write note IntegrityPlan", "mode": "plan"},
    )
    assert planned.status_code == 200, planned.text
    task_id = planned.json()["task_id"]
    path = cfg.data_dir / "state_checkpoint.enc"
    original = path.read_bytes()
    copied = cfg.data_dir / "state_checkpoint.copy"
    copied.write_bytes(original)
    raw = json.loads(Fernet(key.encode("ascii")).decrypt(copied.read_bytes()))
    assert raw["tasks"][task_id]["raw_input"] == "Write note IntegrityPlan"
    assert raw["tasks"][task_id]["plan_digest"]
    raw["tasks"][task_id]["raw_input"] = "ALTERED PLAN TEXT"
    copied.write_bytes(Fernet(key.encode("ascii")).encrypt(json.dumps(raw).encode("utf-8")))
    path.write_bytes(copied.read_bytes())
    altered_bytes = path.read_bytes()

    restarted = TestClient(create_app(cfg))
    ready = restarted.get("/ready").json()
    assert ready == {"status": "ready", "checkpoint_ok": True}
    owner = _pair(restarted)
    kept = restarted.get(f"/tasks/{task_id}", headers=owner)
    assert kept.status_code == 200, kept.text
    assert kept.json()["raw_input"] == "Write note IntegrityPlan"
    assert kept.json()["status"] == "planned"
    diagnostics = restarted.get("/diagnostics", headers=owner).json()
    assert {"task_id": task_id, "reason": "plan_digest_mismatch"} in diagnostics["checkpoint_conflicts"]
    notes = restarted.get("/notes", headers=owner).json()
    assert any(item["content"] == "unrelated progress" for item in notes)
    hidden = restarted.get(f"/tasks/{task_id}", headers=_pair(restarted, USER_B_KEY))
    assert hidden.status_code == 404
    other = restarted.get("/diagnostics", headers=_pair(restarted, USER_B_KEY)).json()
    assert other["checkpoint_conflicts"] == []
    assert path.read_bytes() == altered_bytes
