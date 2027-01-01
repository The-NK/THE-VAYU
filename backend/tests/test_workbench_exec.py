"""Research workbench presets: quick and deep budgets differ on the same topic."""

from __future__ import annotations

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "L" * 36


def test_exec091_quick_and_deep_presets_use_different_budgets(tmp_path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": f"Bearer {OWNER_KEY}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    quick = client.post(
        "/research/query",
        json={
            "query": "Estimate study",
            "test_fixture": "conflict",
            "preset": "quick",
            "limit": 2,
            "force_refresh": True,
        },
    ).json()
    deep = client.post(
        "/research/query",
        json={
            "query": "Estimate study",
            "test_fixture": "conflict",
            "preset": "deep",
            "limit": 6,
            "force_refresh": True,
        },
    ).json()
    providers = client.get("/research/providers").json()["presets"]
    assert quick["preset"] == "quick"
    assert deep["preset"] == "deep"
    assert quick["budget"]["max_calls"] == providers["quick"]["max_calls"] == 1
    assert deep["budget"]["max_calls"] == providers["deep"]["max_calls"] == 4
    assert quick["budget"]["max_results"] == providers["quick"]["max_results"] == 2
    assert deep["budget"]["max_results"] == providers["deep"]["max_results"] == 6
    assert quick["budget"]["max_calls"] != deep["budget"]["max_calls"]
    assert len(quick["evidence"]) <= 2
