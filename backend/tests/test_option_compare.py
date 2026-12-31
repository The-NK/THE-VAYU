"""Option comparison keeps cost kinds, mismatches, and advice-only outcomes."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "Y" * 36


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    app = create_app(
        VayuConfig(data_dir=tmp_path, encryption_key=Fernet.generate_key().decode("ascii"))
    )
    owner = TestClient(app)
    owner.headers["Authorization"] = (
        "Bearer " + owner.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    )
    return owner


def test_compare_separates_cost_kinds_and_stays_advice_only(client: TestClient):
    ranked = client.post(
        "/research/compare",
        json={
            "region": "IN",
            "target_unit": "month",
            "options": [
                {
                    "name": "Plan A",
                    "list_price": 100,
                    "recurring": 10,
                    "usage_estimate": 5,
                    "fee": 0,
                    "currency": "INR",
                    "region": "IN",
                    "unit": "month",
                    "as_of": "2026-12-01",
                },
                {
                    "name": "Plan B",
                    "list_price": 80,
                    "recurring": 20,
                    "usage_estimate": 5,
                    "fee": 0,
                    "currency": "INR",
                    "region": "IN",
                    "unit": "month",
                    "as_of": "2026-12-01",
                },
            ],
        },
    ).json()
    assert ranked["conditional_only"] is False
    assert ranked["lowest_known_option"] == "Plan B"
    assert ranked["options"][0]["costs"]["list_price"] == 100
    assert ranked["options"][0]["costs"]["recurring"] == 10
    assert ranked["options"][0]["costs"]["usage_estimate"] == 5
    assert "Lowest total known cost is Plan B" in ranked["recommendation"]
    assert ranked["side_effect"] == "none_advice_only"
    assert ranked["purchase_executed"] is False

    incomplete = client.post(
        "/research/compare",
        json={
            "region": "IN",
            "target_unit": "month",
            "options": [
                {
                    "name": "Plan A",
                    "price": 100,
                    "currency": "INR",
                    "region": "IN",
                    "unit": "month",
                    "as_of": "2026-12-01",
                },
                {
                    "name": "Plan B",
                    "price": None,
                    "currency": "USD",
                    "region": "US",
                    "unit": "year",
                    "as_of": "2026-11-01",
                },
            ],
        },
    ).json()
    assert incomplete["conditional_only"] is True
    assert incomplete["unknowns"]
    assert any("currencies" in item for item in incomplete["mismatches"])
    assert any("dates" in item for item in incomplete["mismatches"])
    assert incomplete["lowest_known_option"] is None
    assert "Conditional comparison only" in incomplete["recommendation"]
    assert incomplete["purchase_executed"] is False
