"""Backend checks for interrupted brief recovery and catalog snapshot refresh."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "c" * 36
USER_B_KEY = "d" * 36
DOCUMENTED = "https://integrate.api.nvidia.com/v1/models"


def _make(tmp_path: Path, monkeypatch) -> tuple[VayuConfig, object, TestClient]:
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_ce125_network_stop_resumes_without_repeating_research(tmp_path, monkeypatch):
    cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    started = client.post(
        "/workflows/brief",
        headers=owner,
        json={
            "query": "json api",
            "relative_path": "out/ce125",
            "test_fixture": "docs_rank",
            "halt_after_research": True,
        },
    )
    assert started.status_code == 200, started.text
    body = started.json()
    assert body["status"] == "interrupted"
    assert body["research_complete"] is True
    assert body["research_calls"] == 1
    assert body["export_count"] == 0
    assert body["network_stopped"] is True
    workspace = app.state.vayu.tools.sandbox_for_account("owner").workspace_dir
    assert not list(workspace.rglob("ce125.pdf"))
    restarted = TestClient(create_app(cfg))
    resumed_owner = _pair(restarted)
    hidden = restarted.post(
        "/workflows/brief/resume",
        headers=_pair(restarted, USER_B_KEY),
        json={"workflow_id": body["workflow_id"], "test_fixture": "docs_rank"},
    )
    assert hidden.status_code == 404
    resumed = restarted.post(
        "/workflows/brief/resume",
        headers=resumed_owner,
        json={"workflow_id": body["workflow_id"], "test_fixture": "docs_rank"},
    )
    assert resumed.status_code == 200, resumed.text
    done = resumed.json()
    assert done["status"] == "completed"
    assert done["research_calls"] == 1
    assert done["export_count"] == 1
    assert done["citations"]
    again = restarted.post(
        "/workflows/brief/resume",
        headers=resumed_owner,
        json={"workflow_id": body["workflow_id"], "test_fixture": "docs_rank"},
    ).json()
    assert again["research_calls"] == 1
    assert again["export_count"] == 1
    pdfs = list(cfg.data_dir.rglob("ce125.pdf"))
    assert len(pdfs) == 1


def test_ce125_unavailable_search_writes_no_brief(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    stopped = client.post(
        "/workflows/brief",
        headers=owner,
        json={
            "query": "json api",
            "relative_path": "out/ce125-stop",
            "test_fixture": "unavailable_503",
        },
    )
    assert stopped.status_code == 200, stopped.text
    body = stopped.json()
    assert body["status"] == "interrupted"
    assert body["research_complete"] is False
    assert body["export_count"] == 0
    assert not list(cfg.data_dir.rglob("ce125-stop.pdf"))
    resumed = client.post(
        "/workflows/brief/resume",
        headers=owner,
        json={"workflow_id": body["workflow_id"], "test_fixture": "docs_rank"},
    )
    assert resumed.status_code == 200, resumed.text
    done = resumed.json()
    assert done["status"] == "completed"
    assert done["research_calls"] == 2
    assert done["export_count"] == 1
    assert len(list(cfg.data_dir.rglob("ce125-stop.pdf"))) == 1


def test_ce032_snapshot_invalidates_removed_ids_and_excludes_modalities(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    assert client.post("/owner/reauth", headers=owner, json={"pairing_key": OWNER_KEY}).status_code == 200
    offline = client.post("/owner/catalog/refresh", headers=owner)
    assert offline.status_code == 200, offline.text
    assert offline.json()["status"] == "offline"
    assert offline.json()["guessed"] is False
    first = client.post(
        "/owner/catalog/refresh",
        headers=owner,
        json={
            "endpoint": DOCUMENTED,
            "max_models": 4,
            "discovered": [
                {"model_id": "nvidia/keep-text", "modalities": ["text"]},
                {"model_id": "nvidia/drop-later", "modalities": ["text", "tools"]},
                {"model_id": "nvidia/audio-only", "modalities": ["audio"]},
            ],
        },
    )
    assert first.status_code == 200, first.text
    snap = first.json()
    assert snap["live_called"] is False
    assert snap["guessed"] is False
    assert "nvidia/audio-only" in snap["excluded_unsupported"]
    assert "nvidia/keep-text" in snap["accepted"]
    second = client.post(
        "/owner/catalog/refresh",
        headers=owner,
        json={
            "endpoint": DOCUMENTED,
            "max_models": 4,
            "discovered": [{"model_id": "nvidia/keep-text", "modalities": ["text"]}],
        },
    ).json()
    assert "nvidia/drop-later" in second["invalidated"]
    kept = next(row for row in second["snapshot"] if row["model_id"] == "nvidia/keep-text")
    dropped = next(row for row in second["snapshot"] if row["model_id"] == "nvidia/drop-later")
    assert kept["invalidated"] is False
    assert kept["capability_verification"] == "unverified"
    assert kept["available"] is False
    assert dropped["invalidated"] is True
    assert dropped["available"] is False
    assert all(row["model_id"] != "nvidia/audio-only" for row in second["snapshot"])
    refused = client.post(
        "/owner/catalog/refresh",
        headers=owner,
        json={
            "endpoint": "https://example.invalid/v1/models",
            "max_models": 2,
            "discovered": [{"model_id": "nvidia/keep-text", "modalities": ["text"]}],
        },
    )
    assert refused.status_code == 422
    over = client.post(
        "/owner/catalog/refresh",
        headers=owner,
        json={
            "endpoint": DOCUMENTED,
            "max_models": 1,
            "discovered": [
                {"model_id": "nvidia/keep-text", "modalities": ["text"]},
                {"model_id": "nvidia/extra", "modalities": ["text"]},
            ],
        },
    )
    assert over.status_code == 422
    denied = client.post(
        "/owner/catalog/refresh",
        headers=_pair(client, USER_B_KEY),
        json={
            "endpoint": DOCUMENTED,
            "max_models": 1,
            "discovered": [{"model_id": "nvidia/keep-text", "modalities": ["text"]}],
        },
    )
    assert denied.status_code == 403
