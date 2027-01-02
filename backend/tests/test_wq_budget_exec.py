"""Owner budget reservation, preview, hard-stop, and non-owner denial checks."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36
USER_KEY = "Z" * 36
SECRET = "sk-budget-openai-5500"


def _client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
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
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "openai",
            "label": "paid",
            "secret_value": SECRET,
            "models": ["gpt-4o-mini"],
        },
    )
    assert added.status_code == 200, added.text
    enabled = client.patch("/owner/catalog/gpt-4o-mini", headers=owner, json={"enabled": True})
    assert enabled.status_code == 200, enabled.text
    return client, owner, other


def test_wq369_two_reservations_stay_inside_the_small_budget(tmp_path, monkeypatch):
    client, owner, _other = _client(tmp_path, monkeypatch)
    limited = client.patch(
        "/owner/budget",
        headers=owner,
        json={"daily_limit_usd": 0.001, "hard_stop": True},
    )
    assert limited.status_code == 200, limited.text
    router = client.app.state.vayu.providers

    def reserve():
        return router.reserve_spend(model_id="gpt-4o-mini", tokens=1000)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(reserve), pool.submit(reserve)]
        results = [future.result() for future in futures]
    assert all(item.get("status") == "reserved" for item in results)
    assert all(item.get("paid_called") is False for item in results)
    usage = client.get("/owner/usage", headers=owner).json()
    assert usage["reserved_usd"] <= 0.001
    assert usage["estimated_spend_usd"] == 0
    assert usage["request_count"] == 0
    assert SECRET not in str(usage)


def test_wq370_spend_preview_starts_nothing(tmp_path, monkeypatch):
    client, owner, _other = _client(tmp_path, monkeypatch)
    client.patch("/owner/budget", headers=owner, json={"daily_limit_usd": 0.001, "hard_stop": True})
    before = client.get("/owner/usage", headers=owner).json()
    preview = client.post(
        "/owner/spend/preview",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["started"] is False
    assert body["paid_called"] is False
    assert body["within_budget"] is True
    after = client.get("/owner/usage", headers=owner).json()
    assert after["reserved_usd"] == before["reserved_usd"]
    assert after["estimated_spend_usd"] == before["estimated_spend_usd"]
    assert after["request_count"] == before["request_count"]


def test_wq371_usage_above_the_reservation_reports_actual_spend_and_stops_later_reserve(
    tmp_path, monkeypatch
):
    client, owner, _other = _client(tmp_path, monkeypatch)
    client.patch("/owner/budget", headers=owner, json={"daily_limit_usd": 0.001, "hard_stop": True})
    reserved = client.post(
        "/owner/spend/reserve",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    ).json()
    assert reserved["status"] == "reserved"
    completed = client.post(
        f"/owner/spend/reserve/{reserved['reservation_id']}/complete",
        headers=owner,
        json={"actual_tokens": 5000, "input_tokens": 3000, "output_tokens": 2000},
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["actual_cost_usd"] > reserved["reserved_usd"]
    assert completed.json()["paid_called"] is False
    usage = client.get("/owner/usage", headers=owner).json()
    assert usage["estimated_spend_usd"] == completed.json()["actual_cost_usd"]
    assert usage["estimated_spend_usd"] > 0.001
    later = client.post(
        "/owner/spend/reserve",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    )
    assert later.status_code == 200, later.text
    assert later.json()["reserved"] is False
    assert later.json()["paid_called"] is False
    assert "Daily spend hard-stop" in later.json()["budget_reason"]


def test_wq372_non_owner_cannot_raise_the_budget_or_authorize_paid_fallback(tmp_path, monkeypatch):
    client, owner, other = _client(tmp_path, monkeypatch)
    before = client.get("/owner/usage", headers=owner).json()["budget"]
    denied = client.patch(
        "/owner/budget",
        headers=other,
        json={"daily_limit_usd": 9, "paid_fallback_authorized": True},
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "owner_required"
    after = client.get("/owner/usage", headers=owner).json()["budget"]
    assert after["daily_limit_usd"] == before["daily_limit_usd"]
    assert after["paid_fallback_authorized"] is False
    assert client.get("/owner/spend/fallback", headers=owner).json()["authorized"] is False
    dispatch = client.post(
        "/providers/paid-dispatch",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    ).json()
    assert dispatch["denied"] is True
    assert dispatch["paid_called"] is False


def test_wq373_wq374_cancel_releases_unused_reservation_and_keeps_consumed_cost(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_KEY}")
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
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={
            "provider": "openai",
            "label": "paid",
            "secret_value": SECRET,
            "models": ["gpt-4o-mini"],
        },
    )
    assert added.status_code == 200, added.text
    enabled = client.patch("/owner/catalog/gpt-4o-mini", headers=owner, json={"enabled": True})
    assert enabled.status_code == 200, enabled.text
    client.patch("/owner/budget", headers=owner, json={"daily_limit_usd": 1, "hard_stop": True})
    unused = client.post(
        "/owner/spend/reserve",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    ).json()
    assert unused["status"] == "reserved"
    denied = client.post(
        f"/owner/spend/reserve/{unused['reservation_id']}/cancel",
        headers=other,
    )
    assert denied.status_code == 403
    before = client.get("/owner/usage", headers=owner).json()
    assert before["reserved_usd"] > 0
    cancelled = client.post(
        f"/owner/spend/reserve/{unused['reservation_id']}/cancel",
        headers=owner,
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["paid_called"] is False
    again = client.post(
        f"/owner/spend/reserve/{unused['reservation_id']}/cancel",
        headers=owner,
    ).json()
    assert again["status"] == "cancelled"
    assert again["duplicate_release"] is False
    released = client.get("/owner/usage", headers=owner).json()
    assert released["reserved_usd"] == 0
    assert released["estimated_spend_usd"] == 0
    late = client.post(
        f"/owner/spend/reserve/{unused['reservation_id']}/complete",
        headers=owner,
        json={"actual_tokens": 1000},
    )
    assert late.status_code == 409
    assert late.json()["detail"] == "reservation_cancelled"
    assert client.get("/owner/usage", headers=owner).json()["estimated_spend_usd"] == 0
    ledger = tmp_path / "data" / "spend_ledger.enc"
    assert ledger.exists()
    assert SECRET.encode() not in ledger.read_bytes()
    restarted = TestClient(create_app(cfg))
    token = restarted.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    restored = restarted.get("/owner/usage", headers=headers).json()
    assert restored["reserved_usd"] == 0
    assert restored["estimated_spend_usd"] == 0
    replay = restarted.post(
        f"/owner/spend/reserve/{unused['reservation_id']}/complete",
        headers=headers,
        json={"actual_tokens": 1000},
    )
    assert replay.status_code == 409
    assert replay.json()["detail"] == "reservation_cancelled"
    enabled_again = restarted.patch("/owner/catalog/gpt-4o-mini", headers=headers, json={"enabled": True})
    assert enabled_again.status_code == 200, enabled_again.text
    consumed = restarted.post(
        "/owner/spend/reserve",
        headers=headers,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    ).json()
    assert consumed["status"] == "reserved"
    settled = restarted.post(
        f"/owner/spend/reserve/{consumed['reservation_id']}/complete",
        headers=headers,
        json={"actual_tokens": 1000},
    )
    assert settled.status_code == 200, settled.text
    spent = restarted.get("/owner/usage", headers=headers).json()["estimated_spend_usd"]
    assert spent > 0
    blocked = restarted.post(
        f"/owner/spend/reserve/{consumed['reservation_id']}/cancel",
        headers=headers,
    )
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "reservation_already_completed"
    again = TestClient(create_app(cfg))
    token2 = again.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    kept_headers = {"Authorization": f"Bearer {token2}"}
    kept = again.get("/owner/usage", headers=kept_headers).json()
    assert kept["estimated_spend_usd"] == spent
    assert kept["reserved_usd"] == 0
    assert kept["request_count"] == 0
    still = again.post(
        f"/owner/spend/reserve/{consumed['reservation_id']}/cancel",
        headers=kept_headers,
    )
    assert still.status_code == 409
    assert again.get("/owner/usage", headers=kept_headers).json()["estimated_spend_usd"] == spent


def test_wq375_local_answer_still_works_after_the_daily_hard_stop(tmp_path, monkeypatch):
    client, owner, _other = _client(tmp_path, monkeypatch)
    client.patch("/owner/budget", headers=owner, json={"daily_limit_usd": 0.001, "hard_stop": True})
    reserved = client.post(
        "/owner/spend/reserve",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    ).json()
    client.post(
        f"/owner/spend/reserve/{reserved['reservation_id']}/complete",
        headers=owner,
        json={"actual_tokens": 5000},
    )
    blocked = client.post(
        "/owner/spend/reserve",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    ).json()
    assert blocked["reserved"] is False
    answered = client.post(
        "/commands",
        headers=owner,
        json={"text": "calculate 2 + 2", "mode": "ask"},
    )
    assert answered.status_code == 200, answered.text
    assert "4" in answered.json()["summary"]
    still = client.post(
        "/owner/spend/reserve",
        headers=owner,
        json={"model_id": "gpt-4o-mini", "tokens": 1000},
    ).json()
    assert still["reserved"] is False
    assert still["paid_called"] is False
