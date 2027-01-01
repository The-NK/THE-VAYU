"""Chart and HTML slide workflow with measured values and interrupted export."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

OWNER_KEY = "3" * 36
USER_B_KEY = "4" * 36
LABELS = ["Mon", "Tue", "Wed"]
VALUES = [3, 5, 4]


def _make(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", OWNER_KEY)
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"user_b:{USER_B_KEY}")
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    app = create_app(cfg)
    return cfg, app, TestClient(app)


def _pair(client: TestClient, key: str = OWNER_KEY) -> dict[str, str]:
    response = client.post("/pair", headers={"Authorization": f"Bearer {key}"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _grant(client: TestClient, headers: dict[str, str]) -> None:
    granted = client.patch("/permissions/files.sandbox", headers=headers, json={"granted": True})
    assert granted.status_code == 200, granted.text


def _payload(**extra):
    body = {
        "relative_path": "out/chart",
        "title": "Series",
        "labels": LABELS,
        "values": VALUES,
    }
    body.update(extra)
    return body


def test_wq265_chart_and_html_slides_keep_the_measured_values(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    started = client.post("/workflows/chart", headers=owner, json=_payload(relative_path="out/wq265"))
    assert started.status_code == 200, started.text
    body = started.json()
    assert body["status"] == "completed"
    assert body["artifact"]["format"] == "slides_html"
    assert body["artifact"]["verified"] is True
    svg = body["chart"]["svg"]
    html = next(app.state.vayu.config.data_dir.rglob("wq265.html")).read_text(encoding="utf-8")
    for label, value in zip(LABELS, VALUES, strict=True):
        assert label in svg and str(value) in svg
        assert label in html and str(value) in html
    assert "pptx" not in html.lower()
    assert not list(app.state.vayu.config.data_dir.rglob("*.pptx"))


def test_wq266_chart_preview_writes_nothing(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    preview = client.post(
        "/workflows/chart/preview",
        headers=owner,
        json=_payload(relative_path="out/wq266"),
    )
    assert preview.status_code == 200, preview.text
    assert preview.json()["written"] is False
    assert preview.json()["dispatched"] is False
    assert not list(app.state.vayu.config.data_dir.rglob("wq266.html"))


def test_wq267_long_slide_text_splits_instead_of_clipping(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    started = client.post(
        "/workflows/chart",
        headers=owner,
        json=_payload(relative_path="out/wq267", bullet=" ".join(["token"] * 80)),
    )
    assert started.status_code == 200, started.text
    artifact = started.json()["artifact"]
    assert artifact["slide_count"] >= 2 or artifact["overflow_splits"] >= 1
    html = next(app.state.vayu.config.data_dir.rglob("wq267.html")).read_text(encoding="utf-8")
    assert html.count("token") >= 80


def test_wq268_invented_benchmark_is_rejected(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    refused = client.post(
        "/workflows/chart",
        headers=owner,
        json=_payload(relative_path="out/wq268", claim="The benchmark result was 99."),
    )
    assert refused.status_code == 422
    assert refused.json()["detail"] == "unsupported_chart_claim"
    assert not list(app.state.vayu.config.data_dir.rglob("wq268.html"))
    pptx = client.post(
        "/workflows/chart",
        headers=owner,
        json=_payload(relative_path="out/wq268-pptx", format="pptx"),
    )
    assert pptx.status_code == 422
    assert "zero fake files" in pptx.json()["detail"]
    assert not list(app.state.vayu.config.data_dir.rglob("*.pptx"))


def test_wq269_stop_after_chart_writes_no_slides(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    stopped = client.post(
        "/workflows/chart",
        headers=owner,
        json=_payload(relative_path="out/wq269", halt_after_chart=True),
    )
    assert stopped.status_code == 200, stopped.text
    body = stopped.json()
    assert body["status"] == "charted"
    assert body["chart_calls"] == 1
    assert body["export_count"] == 0
    assert "5" in body["chart"]["svg"]
    assert not list(app.state.vayu.config.data_dir.rglob("wq269.html"))


def test_wq270_resume_reuses_the_chart_and_writes_one_deck(tmp_path, monkeypatch):
    cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    stopped = client.post(
        "/workflows/chart",
        headers=owner,
        json=_payload(relative_path="out/wq270", halt_after_chart=True),
    ).json()
    restarted = TestClient(create_app(cfg))
    resumed_owner = _pair(restarted)
    restarted.patch("/permissions/files.sandbox", headers=resumed_owner, json={"granted": True})
    hidden = restarted.post(
        "/workflows/chart/resume",
        headers=_pair(restarted, USER_B_KEY),
        json={"workflow_id": stopped["workflow_id"]},
    )
    assert hidden.status_code == 404
    resumed = restarted.post(
        "/workflows/chart/resume",
        headers=resumed_owner,
        json={"workflow_id": stopped["workflow_id"]},
    )
    assert resumed.status_code == 200, resumed.text
    body = resumed.json()
    assert body["status"] == "completed"
    assert body["chart_calls"] == 1
    assert body["export_count"] == 1
    assert body["chart"]["svg"] == stopped["chart"]["svg"]
    again = restarted.post(
        "/workflows/chart/resume",
        headers=resumed_owner,
        json={"workflow_id": stopped["workflow_id"]},
    ).json()
    assert again["export_count"] == 1
    assert again["chart_calls"] == 1


def test_wq271_repeat_after_rejected_claim_still_exports_the_series(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    _grant(client, owner)
    refused = client.post(
        "/workflows/chart",
        headers=owner,
        json=_payload(relative_path="out/wq271-bad", claim="The benchmark result was 99."),
    )
    assert refused.status_code == 422
    repeated = client.post(
        "/workflows/chart",
        headers=owner,
        json=_payload(relative_path="out/wq271"),
    )
    assert repeated.status_code == 200, repeated.text
    assert repeated.json()["artifact"]["format"] == "slides_html"
    html = next(app.state.vayu.config.data_dir.rglob("wq271.html")).read_text(encoding="utf-8")
    assert "Mon" in html and "5" in html
