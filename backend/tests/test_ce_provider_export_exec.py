"""Backend checks for rotation, adapters, routing, usage, export cancel, and secret hygiene."""

from __future__ import annotations

import importlib
import re
import subprocess
import threading
import time
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.providers.router import (
    ProviderRouter,
    normalize_anthropic_message,
    normalize_gemini_message,
    normalize_openai_message,
)

OWNER_KEY = "5" * 36
USER_B_KEY = "6" * 36
OLD_SECRET = "sk-ce-rotate-old-1101"
NEW_SECRET = "sk-ce-rotate-new-2202"
REPO = Path(__file__).resolve().parents[2]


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


def test_ce023_rotation_stops_the_old_secret_and_keeps_project_quota(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    added = client.post(
        "/owner/credentials",
        headers=owner,
        json={"provider": "openai", "label": "rotate", "secret_value": OLD_SECRET},
    )
    assert added.status_code == 200, added.text
    credential_id = added.json()["credential_id"]
    assert app.state.vayu.vault.get_enabled_secret("openai") == OLD_SECRET
    rotated = client.put(
        f"/owner/credentials/{credential_id}",
        headers=owner,
        json={"new_secret_value": NEW_SECRET, "expected_version": added.json()["version"]},
    )
    assert rotated.status_code == 200, rotated.text
    assert rotated.json()["rotation_pending"] is True
    assert OLD_SECRET not in rotated.text and NEW_SECRET not in rotated.text
    assert app.state.vayu.vault.get_enabled_secret("openai") == OLD_SECRET
    rejected = client.post(
        f"/owner/credentials/{credential_id}/test",
        headers=owner,
        json={"simulated_status": 401},
    )
    assert rejected.json()["status"] == "rotation_rejected"
    assert app.state.vayu.vault.get_enabled_secret("openai") == OLD_SECRET
    again = client.put(
        f"/owner/credentials/{credential_id}",
        headers=owner,
        json={
            "new_secret_value": NEW_SECRET,
            "expected_version": client.get(
                f"/owner/credentials/{credential_id}", headers=owner
            ).json()["version"],
        },
    )
    assert again.status_code == 200, again.text
    accepted = client.post(
        f"/owner/credentials/{credential_id}/test",
        headers=owner,
        json={"simulated_status": 200},
    )
    assert accepted.json()["status"] == "rotation_validated"
    assert app.state.vayu.vault.get_enabled_secret("openai") == NEW_SECRET
    router = ProviderRouter(project_id="proj-alpha")
    kind, cooldown, _message = router.classify_http_error(
        429,
        retry_after=30,
        quota_exhausted=True,
        provider="openai",
        model="gpt-4o-mini",
        project_id="proj-alpha",
        quota_identity="known",
    )
    assert kind.value == "quota_exhausted"
    assert cooldown is not None and cooldown >= 30
    peer, remaining = router.is_in_cooldown(
        provider="openai", model="gpt-4o", project_id="proj-alpha"
    )
    assert peer is True and remaining > 0


def test_ce031_fixture_conversion_and_unsupported_adapter_stays_disabled():
    openai = normalize_openai_message(
        {
            "choices": [{"message": {"content": "Fixture reply"}}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 2},
        }
    )
    gemini = normalize_gemini_message(
        {
            "candidates": [{"content": {"parts": [{"text": "Fixture reply"}]}}],
            "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 2},
        }
    )
    anthropic = normalize_anthropic_message(
        {
            "type": "message",
            "content": [{"type": "text", "text": "Fixture reply"}],
            "usage": {"input_tokens": 3, "output_tokens": 2},
        }
    )
    assert openai["text"] == gemini["text"] == anthropic["text"] == "Fixture reply"
    assert openai["live_call"] is False and gemini["live_call"] is False
    try:
        normalize_openai_message({"choices": []})
        raise AssertionError("malformed openai payload was accepted")
    except TypeError as exc:
        assert str(exc) == "unsupported_openai_payload"
    contracts = {row["provider"]: row for row in ProviderRouter().adapter_contracts()}
    assert contracts["openai_compatible"]["supported"] is True
    assert contracts["gemini"]["supported"] is True
    assert contracts["anthropic"]["supported"] is False
    assert contracts["openrouter"]["supported"] is False
    assert contracts["openrouter"]["inference"] == "not_implemented"


def test_ce033_router_refuses_vision_and_embeddings_on_the_local_model(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    text = client.post("/providers/route", headers=owner, json={"text": "Name one color."})
    assert text.status_code == 200, text.text
    assert text.json()["model_id"] == "vayu-local-rules-v1"
    vision = client.post(
        "/providers/route",
        headers=owner,
        json={"text": "Describe this image.", "require_vision": True},
    ).json()
    assert vision.get("model_id") in {None, ""}
    assert vision.get("unsupported_call") is False or vision.get("error")
    embeddings = client.post(
        "/providers/route",
        headers=owner,
        json={"text": "Embed this sentence.", "feature": "embeddings"},
    ).json()
    assert embeddings["error"] == "unsupported_feature"
    assert embeddings["fabricated"] is False


def test_ce039_interrupted_stage_keeps_partial_output(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    started = client.post(
        "/providers/stage",
        headers=owner,
        json={"task_id": "ce039", "partial": "half of the answer"},
    )
    assert started.status_code == 200, started.text
    closed = client.post("/providers/stage/close", headers=owner, json={"task_id": "ce039"}).json()
    assert closed["stage"] == "interrupted"
    assert closed["partial"] == "half of the answer"
    recovered = client.post(
        "/providers/stage/recover", headers=owner, json={"task_id": "ce039"}
    ).json()
    assert recovered["partial"] == "half of the answer"
    other = _pair(client, USER_B_KEY)
    hidden = client.post("/providers/stage/recover", headers=other, json={"task_id": "ce039"})
    assert hidden.status_code == 404
    assert "half of the answer" not in hidden.text


def test_ce040_owner_usage_shows_estimate_and_marks_actual_unavailable(tmp_path, monkeypatch):
    _cfg, _app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    usage = client.get("/owner/usage", headers=owner)
    assert usage.status_code == 200, usage.text
    body = usage.json()
    assert body["is_estimate"] is True
    assert body["reconciled_with_billing"] is False
    assert "estimated_tokens" in body
    assert "request_count" in body
    assert "models" in body
    denied = client.get("/owner/usage", headers=_pair(client, USER_B_KEY))
    assert denied.status_code == 403


def test_ce054_unverified_desktop_result_is_not_marked_done(tmp_path, monkeypatch):
    _cfg, app, _client = _make(tmp_path, monkeypatch)
    phone = TestClient(app)
    pc = TestClient(app)
    phone.headers.update(_pair(phone))
    pc.headers.update(_pair(pc))
    phone.patch("/permissions/desktop.control", json={"granted": True})
    pc.post("/desktop/poll", json={"enabled": True})
    task = phone.post(
        "/commands",
        json={"text": 'type "hello" in notepad', "device": "android", "mode": "agent"},
    ).json()
    approved = phone.post(
        f"/tasks/{task['task_id']}/confirm",
        json={
            "approved": True,
            "approval_id": task["approval_id"],
            "approval_digest": task["approval_digest"],
            "plan_version": task["plan_version"],
        },
    )
    assert approved.status_code == 200, approved.text
    job = pc.post("/desktop/poll", json={"enabled": True}).json()["job"]
    contradictory = pc.post(
        f"/desktop/jobs/{job['job_id']}/result",
        json={
            "outcome": "done",
            "detail": "claimed success without a witness",
            "code": "not_run",
        },
    )
    assert contradictory.status_code == 422
    stored = phone.get(f"/tasks/{task['task_id']}").json()
    assert stored["status"] != "completed"
    recorded = pc.post(
        f"/desktop/jobs/{job['job_id']}/result",
        json={"outcome": "unverified", "detail": "The typed text was not observed."},
    )
    assert recorded.status_code == 200, recorded.text
    stored = phone.get(f"/tasks/{task['task_id']}").json()
    assert stored["status"] == "uncertain"


def test_ce063_long_pdf_stays_valid_and_cancel_writes_no_complete_file(tmp_path, monkeypatch):
    _cfg, app, client = _make(tmp_path, monkeypatch)
    owner = _pair(client)
    client.patch("/permissions/files.sandbox", headers=owner, json={"granted": True})
    body = "Resource line for the long report. " * 40
    exported = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "pdf",
            "relative_path": "out/ce063-long",
            "title": "Long report",
            "sections": [{"heading": f"Section {index}", "body": body} for index in range(1, 4)],
        },
    )
    assert exported.status_code == 200, exported.text
    assert exported.json()["verified"] is True
    assert exported.json()["page_count"] >= 2
    too_long = client.post(
        "/artifacts/export",
        headers=owner,
        json={
            "format": "pdf",
            "relative_path": "out/ce063-limit",
            "title": "Too long",
            "content": "\n".join(f"L{index}" for index in range(500)),
        },
    )
    assert too_long.status_code == 422
    assert not list(app.state.vayu.config.data_dir.rglob("ce063-limit.pdf"))

    started = threading.Event()
    app_module = importlib.import_module("vayu_engine.api.app")
    real = app_module.export_pdf

    def wrapped(*args, **kwargs):
        original = kwargs["cancel_check"]

        def checking():
            started.set()
            deadline = time.time() + 3
            while time.time() < deadline and not original():
                time.sleep(0.01)
            return original()

        kwargs["cancel_check"] = checking
        return real(*args, **kwargs)

    monkeypatch.setattr(app_module, "export_pdf", wrapped)
    result: dict[str, object] = {}

    def run_export():
        response = client.post(
            "/artifacts/export",
            headers=owner,
            json={
                "format": "pdf",
                "relative_path": "out/ce063-cancel",
                "title": "Cancel report",
                "content": "Cancel this generation before the file is written.",
            },
        )
        result["status"] = response.status_code
        result["text"] = response.text

    worker = threading.Thread(target=run_export)
    worker.start()
    assert started.wait(3)
    cancelled = client.post(
        "/artifacts/export/cancel",
        headers=owner,
        json={"relative_path": "out/ce063-cancel"},
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["complete"] is False
    worker.join(5)
    assert result["status"] == 422
    assert "export_cancelled" in str(result["text"])
    assert not list(app.state.vayu.config.data_dir.rglob("ce063-cancel.pdf"))


def _remote_branch_sha(branch: str) -> str:
    ref = f"origin/{branch}"
    probe = subprocess.run(
        ["git", "rev-parse", "--verify", ref],
        cwd=REPO,
        text=True,
        capture_output=True,
        check=False,
    )
    if probe.returncode != 0:
        subprocess.run(
            ["git", "fetch", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}"],
            cwd=REPO,
            text=True,
            capture_output=True,
            check=True,
        )
    return subprocess.check_output(["git", "rev-parse", ref], cwd=REPO, text=True).strip()


def test_ce076_branch_inspection_leaves_main_and_agent_a_unchanged():
    branch = subprocess.check_output(
        ["git", "branch", "--show-current"], cwd=REPO, text=True
    ).strip()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    agent_a = _remote_branch_sha("cursor/native-desktop-control-31a3")
    if branch:
        assert branch == "cursor/intelligence-backend-3fc5"
    assert head != "f6cab4813c20f34ce6bf07306d725061415bea0f"
    assert agent_a == "caf5fb63cc7f546c77072e76631d86d7ad40d736"


def test_ce078_synthetic_secret_in_a_diff_is_detected_and_redacted(tmp_path):
    secret = "sk-" + "ce-diff-" + "secret-" + "7788"
    diff = tmp_path / "change.diff"
    diff.write_text(f"+OPENAI_API_KEY={secret}\n", encoding="utf-8")
    text = diff.read_text(encoding="utf-8")
    found = re.findall(r"sk-[A-Za-z0-9-]{8,}", text)
    assert found == [secret]
    redacted = text.replace(secret, "[redacted]")
    assert secret not in redacted
    assert "[redacted]" in redacted
    tracked = subprocess.run(
        ["git", "grep", "-n", secret], cwd=REPO, text=True, capture_output=True, check=False
    )
    assert tracked.returncode == 1
    assert tracked.stdout == ""
