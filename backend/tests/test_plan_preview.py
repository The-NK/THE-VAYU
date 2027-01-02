"""Plan-mode previews for the desktop requests A2 recorded as contract failures."""

from __future__ import annotations

import secrets

import pytest
from fastapi.testclient import TestClient

from vayu_engine.agent.plan_preview import installed_display_names
from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig


REQUESTS = {
    "WQ-018": "Pin Vayu then unpin and focus chosen editor.",
    "WQ-114": "Ask to open the specified app from trusted installed catalog.",
    "WQ-122": "Find named control by role, visible label and window scope; preview then activate.",
    "WQ-130": "Select specified row, open details using documented action semantics.",
    "WQ-138": "Scroll down one viewport, then return to original section.",
    "WQ-146": "Type provided paragraph exactly into current editor; save only if asked.",
    "WQ-154": "Navigate to next tab or invoke user-requested copy in selected app.",
    "WQ-162": "Switch to requested window and close it only after resolving unsaved prompt.",
    "WQ-170": "Arrange editor and browser side-by-side, then restore prior positions.",
    "WQ-178": "Preview preset; open or arrange only approved listed apps.",
    "WQ-186": "Capture only selected region when required to answer user question.",
    "WQ-194": "Locate requested visible control in image and revalidate before permitted action.",
    "WQ-202": "Open page requested by user and show relevant section.",
    "WQ-210": "Fill user-specified values and preview without submission.",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    key = secrets.token_urlsafe(32)
    monkeypatch.setenv("VAYU_PAIRING_KEY", key)
    app = create_app(VayuConfig(data_dir=tmp_path))
    session = TestClient(app)
    token = session.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    session.headers["Authorization"] = f"Bearer {token}"
    return session


@pytest.mark.parametrize("case_id,text", list(REQUESTS.items()))
def test_plan_preview_names_target_and_postconditions(client, case_id, text):
    task = client.post("/commands", json={"text": text, "mode": "plan"}).json()
    assert task["status"] == "planned"
    assert task["steps"]
    for step in task["steps"]:
        proposal = step["proposal"]
        assert proposal["summary"] != "Unsupported step"
        assert proposal["summary"] != text.rstrip(".")
        assert proposal.get("target_app")
        assert proposal["target_app"] != "Vayu" or case_id == "WQ-018"
        params = proposal.get("parameters") or {}
        assert params.get("postconditions")
        assert params.get("permissions")
        assert step["status"] == "planned"
        assert step["result_summary"] == "Planned only — not executed."
    if case_id == "WQ-146":
        proposal = task["steps"][0]["proposal"]
        assert proposal["target_app"] == "Current editor"
        assert "the provided paragraph exactly" not in str(proposal.get("parameters"))
        assert "Save only if asked" not in (proposal.get("target_app") or "")
    if case_id == "WQ-202":
        proposal = task["steps"][0]["proposal"]
        assert proposal["action_type"] != "open_app"
        assert proposal["target_app"] == "Browser"
    if case_id == "WQ-114":
        params = task["steps"][0]["proposal"]["parameters"]
        assert "candidates" in params
        names = params["candidates"]
        installed = installed_display_names()
        if "ODBC Data Sources (32-bit)" in installed:
            assert "ODBC Data Sources (32-bit)" in names
            assert "ODBC Data Sources (64-bit)" in names
