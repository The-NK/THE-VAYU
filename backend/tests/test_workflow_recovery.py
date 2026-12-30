"""Synthetic two-account tests of the actual API and encrypted filesystem."""

import hashlib
import json
import os
import secrets
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig


@pytest.fixture
def setup(tmp_path, monkeypatch):
    keys = [secrets.token_hex(32) for _ in range(2)]
    monkeypatch.setenv("VAYU_PAIRING_KEY", keys[0])
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", "tester:" + keys[1])
    encryption = Fernet.generate_key()
    config = VayuConfig(data_dir=tmp_path, encryption_key=encryption.decode())

    def boot():
        return TestClient(create_app(config))

    def pair(client, index=0):
        result = client.post("/pair", headers={"Authorization": "Bearer " + keys[index]})
        assert result.is_success
        return {"Authorization": "Bearer " + result.json()["token"]}

    return boot, pair, tmp_path / "state_checkpoint.enc", Fernet(encryption)


def test_scoped_history_and_context(setup):
    boot, pair, path, cipher = setup
    c = boot()
    owner, other = pair(c), pair(c, 1)
    text = "Send message to Maya on Slack saying blue lake"
    task = c.post("/commands", headers=owner, json={"text": text}).json()
    assert "blue lake" in str(task["context_snapshot"])
    assert "default" not in json.loads(cipher.decrypt(path.read_bytes()))["session_context"]
    follow = c.post("/commands", headers=other, json={"text": "use Telegram instead"})
    assert "blue lake" not in follow.text and "Maya" not in follow.text
    assert c.delete("/tasks", headers=owner).is_success
    c = boot()
    assert c.get("/tasks", headers=pair(c)).json() == []
    assert c.get("/tasks", headers=pair(c, 1)).json() == [follow.json()]


def test_mode_bound_retry(setup):
    boot, pair, _, _ = setup
    c = boot()
    payload = {"text": "List events", "mode": "plan"}
    h = {**pair(c), "Idempotency-Key": "same-request"}
    original = c.post("/commands", headers=h, json=payload).json()
    c = boot()
    h.update(pair(c))
    assert c.post("/commands", headers=h, json=payload).json() == original
    assert c.post("/commands", headers=h, json={**payload, "mode": "agent"}).status_code == 409
    assert c.delete("/tasks", headers=h).is_success
    assert c.post("/commands", headers=h, json=payload).status_code == 409


@pytest.mark.parametrize("fault", ["wrong_key", "invalid_task", "missing_section", "wrong_owner"])
def test_wq475_checkpoint_recovery(setup, fault):
    boot, pair, path, cipher = setup
    c = boot()
    owner = pair(c)
    draft = c.post(
        "/commands",
        headers={**owner, "Idempotency-Key": "draft"},
        json={"text": "List events", "mode": "plan"},
    ).json()
    root = path.parent / "file_grants" / hashlib.sha256(b"owner").hexdigest()
    root.mkdir(parents=True)
    (root / "a.txt").write_text("synthetic")
    plan = c.post(
        "/files/bulk/preview",
        headers=owner,
        json={"operations": [{"source": "a.txt", "destination": "b.txt"}]},
    ).json()
    approval = {key: plan[key] for key in ("plan_id", "approval_id", "payload_hash")}
    assert c.post("/files/bulk/execute", headers=owner, json=approval).is_success
    good = path.read_bytes()
    raw = json.loads(cipher.decrypt(good))
    if fault == "invalid_task":
        raw["tasks"][draft["task_id"]]["task_id"] = "different"
    elif fault == "missing_section":
        del raw["reminders"]
    elif fault == "wrong_owner":
        raw["tasks"][draft["task_id"]]["account_id"] = "tester"
    encoder = Fernet(Fernet.generate_key()) if fault == "wrong_key" else cipher
    bad = encoder.encrypt(json.dumps(raw).encode())
    path.write_bytes(bad)
    c = boot()
    assert c.get("/ready").json() == {"status": "degraded", "checkpoint_ok": False}
    assert c.get("/health").is_success
    # Pairing is blocked before any fresh session is issued.
    r = c.post("/pair", headers={"Authorization": "Bearer " + os.environ["VAYU_PAIRING_KEY"]})
    assert r.status_code == 503 and r.json()["detail"] == "checkpoint_recovery_required"
    assert path.read_bytes() == bad
    print(
        fault,
        "503 preserved",
        hashlib.sha256(bad).hexdigest(),
        "backup",
        hashlib.sha256(good).hexdigest(),
    )
    path.write_bytes(good)
    c = boot()
    assert c.get("/ready").json()["checkpoint_ok"]
    assert c.get("/tasks", headers=pair(c)).json() == [draft]
    assert c.get("/tasks", headers=pair(c, 1)).json() == []
    assert (root / "b.txt").read_text() == "synthetic" and not (root / "a.txt").exists()


def test_failed_checkpoint_write_freezes_engine(setup, monkeypatch):
    boot, pair, path, _ = setup
    c = boot()
    h = pair(c)
    payload = {"text": "List events", "mode": "plan"}
    assert c.post("/commands", headers=h, json=payload).is_success
    before = path.read_bytes()

    def fail(*args):
        raise OSError("synthetic disk failure")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", fail)
        assert c.delete("/tasks", headers=h).status_code == 503
    assert c.post("/commands", headers=h, json=payload).status_code == 503
    assert path.read_bytes() == before and not c.get("/ready").json()["checkpoint_ok"]
    c = boot()
    assert len(c.get("/tasks", headers=pair(c)).json()) == 1


def test_wq281_reminder_and_wq284_isolation(setup):
    boot, pair, path, _ = setup
    c = boot()
    h, other = pair(c), pair(c, 1)
    payload = {
        "title": "Synthetic appointment",
        "due_at": "2032-02-10T09:00",
        "timezone": "Asia/Kolkata",
        "idempotency_key": "slot",
    }
    item = c.post("/reminders", headers=h, json=payload).json()
    assert item["due_at_utc"] == "2032-02-10T03:30:00+00:00"
    url = "/reminders/" + item["reminder_id"]
    assert c.post("/reminders", headers=h, json=payload).json() == item
    assert c.post("/reminders", headers=h, json={**payload, "private": False}).status_code == 409
    before = path.read_bytes()
    assert c.patch(url, headers=other, json={"status": "cancelled"}).status_code == 404
    assert c.delete(url, headers=other).status_code == 404
    assert c.get("/reminders", headers=other).json() == []
    assert path.read_bytes() == before
    assert c.get("/reminders", headers=h).json() == [item]
    changed = c.patch(url, headers=h, json={"due_at": "2032-02-10T10:00"}).json()
    assert changed["due_at_utc"] == "2032-02-10T04:30:00+00:00"
    c = boot()
    h = pair(c)
    assert c.get("/reminders", headers=h).json() == [changed]
    cancelled = c.patch(url, headers=h, json={"status": "cancelled"}).json()
    assert cancelled["status"] == "cancelled"
    c = boot()
    assert c.get("/reminders", headers=pair(c)).json() == [cancelled]


@pytest.mark.parametrize(
    ("patch", "detail"),
    [
        ({"due_at": "2030-11-03T01:30"}, "ambiguous_local_time_specify_utc_offset"),
        ({"due_at": "2030-03-10T02:30"}, "nonexistent_local_time_choose_another_time"),
        ({"timezone": "Asia/Kolkata"}, "specify_due_time_for_new_timezone"),
        (
            {"timezone": "Nowhere/Moon", "due_at": "2030-11-03T01:30Z"},
            "invalid_datetime_or_timezone",
        ),
    ],
)
def test_wq283_dst_and_atomic_edit(setup, patch, detail):
    boot, pair, path, _ = setup
    c = boot()
    h = pair(c)
    payload = {"title": "Old", "timezone": "America/New_York", "due_at": "2030-11-03T01:30-04:00"}
    item = c.post("/reminders", headers=h, json=payload).json()
    assert item["due_at_utc"] == "2030-11-03T05:30:00+00:00"
    before = path.read_bytes()
    url = "/reminders/" + item["reminder_id"]
    error = c.patch(url, headers=h, json={"title": "New", **patch})
    assert error.status_code == 422 and error.json()["detail"] == detail
    assert path.read_bytes() == before and c.get("/reminders", headers=h).json() == [item]
    updated = c.patch(url, headers=h, json={"due_at": "2030-11-03T01:30-05:00"}).json()
    assert updated["due_at_utc"] == "2030-11-03T06:30:00+00:00"


@pytest.mark.parametrize(
    ("local", "zone"),
    [
        ("2032-02-10T09:00", "Asia/Calcutta"),
        ("2032-02-10T09:00", "Asia/Kolkata"),
        ("2032-02-10T03:30Z", "UTC"),
    ],
)
def test_equivalent_reminder_instants(setup, local, zone):
    boot, pair, _, _ = setup
    client = boot()
    payload = {"title": "Appointment", "due_at": local, "timezone": zone}
    result = client.post("/reminders", headers=pair(client), json=payload)
    assert result.status_code == 200
    assert result.json()["due_at_utc"] == "2032-02-10T03:30:00+00:00"
