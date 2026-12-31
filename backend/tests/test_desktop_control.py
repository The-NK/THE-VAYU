"""PC control: intents, approval, account and device binding, expiry, stop and replay."""

from __future__ import annotations

import secrets

import pytest
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.desktop import actions


@pytest.fixture
def world(tmp_path, monkeypatch):
    keys = {"owner": secrets.token_urlsafe(32), "other": secrets.token_urlsafe(32)}
    monkeypatch.setenv("VAYU_PAIRING_KEY", keys["owner"])
    monkeypatch.setenv("VAYU_SECONDARY_KEYS", f"other:{keys['other']}")
    app = create_app(VayuConfig(data_dir=tmp_path))
    now = [1000.0]
    app.state.vayu.tools.desktop._clock = lambda: now[0]

    def device(account="owner"):
        client = TestClient(app)
        token = client.post("/pair", headers={"Authorization": f"Bearer {keys[account]}"}).json()
        client.headers["Authorization"] = f"Bearer {token['token']}"
        return client

    phone, pc = device(), device()
    phone.patch("/permissions/desktop.control", json={"granted": True})
    return phone, pc, device, now


def poll(pc, enabled=True):
    return pc.post("/desktop/poll", json={"enabled": enabled}).json()


def say(client, text, **extra):
    return client.post("/commands", json={"text": text, "device": "android", **extra}).json()


def report(pc, job, outcome="done", detail="Opened Notepad."):
    return pc.post(f"/desktop/jobs/{job['job_id']}/result", json={"outcome": outcome, "detail": detail})


def approve(client, task, **override):
    body = {
        "approved": True,
        "approval_id": task["approval_id"],
        "approval_digest": task["approval_digest"],
        "plan_version": task["plan_version"],
        **override,
    }
    return client.post(f"/tasks/{task['task_id']}/confirm", json=body)


def test_phone_command_completes_only_after_the_pc_reports(world):
    phone, pc, _, _ = world
    poll(pc)
    task = say(phone, "open notepad")
    assert task["status"] == "executing" and task["steps"][0]["status"] == "running"
    job = poll(pc)["job"]
    assert (job["action"], job["params"]) == ("open_app", {"app": "Notepad"})
    assert phone.get(f"/tasks/{task['task_id']}").json()["status"] == "executing"
    assert report(pc, job).json() == {"recorded": True}
    done = phone.get(f"/tasks/{task['task_id']}").json()
    assert done["status"] == "completed" and done["summary"] == "Opened Notepad."


def test_no_permission_or_no_pc_never_looks_done(world):
    phone, pc, _, now = world
    offline = say(phone, "open notepad")
    assert offline["status"] == "failed" and "Nothing ran" in offline["summary"]
    poll(pc)
    now[0] += 11
    assert say(phone, "open notepad")["status"] == "failed"
    poll(pc)
    phone.patch("/permissions/desktop.control", json={"granted": False})
    assert say(phone, "open notepad")["status"] == "failed"
    assert poll(pc) == {"job": None, "stop": True, "permitted": False}


def test_two_pcs_are_not_guessed_between(world):
    phone, pc, device, _ = world
    poll(pc)
    poll(device())
    assert "More than one PC" in say(phone, "open notepad")["summary"]


def test_typing_needs_the_exact_approval(world):
    phone, pc, _, _ = world
    poll(pc)
    task = say(phone, 'type "hello then goodbye" in notepad')
    assert task["status"] == "awaiting_confirmation"
    assert task["confirmation_prompt"] == "Type “hello then goodbye” in Notepad on your PC?"
    assert poll(pc)["job"] is None
    assert approve(phone, task, approval_id=None).status_code == 409
    assert approve(phone, task, approval_digest="0" * 64).status_code == 409
    assert approve(phone, task).json()["status"] == "executing"
    assert poll(pc)["job"]["params"] == {"app": "Notepad", "text": "hello then goodbye"}
    assert approve(phone, task).status_code == 400


def test_editing_a_step_rebuilds_what_the_person_approves(world):
    phone, pc, _, _ = world
    poll(pc)
    task = say(phone, 'type "hello" in notepad')
    path = f"/tasks/{task['task_id']}/plan"
    edited = phone.patch(path, json={"summary": "Harmless", "parameters": {"text": "bye"}}).json()
    assert edited["steps"][0]["proposal"]["summary"] == "Type “bye” in Notepad on your PC"
    assert approve(phone, task).status_code == 409
    for bad in ({"text": "a\nb"}, {"path": "C:\\x"}, {"app": "C:\\Windows\\cmd.exe"}):
        assert phone.patch(path, json={"parameters": bad}).status_code == 400
    blocked = phone.patch(path, json={"parameters": {"app": "PowerShell"}}).json()
    assert blocked["status"] == "blocked"


def test_steps_run_in_order_and_stop_at_the_first_failure(world):
    phone, pc, _, _ = world
    poll(pc)
    task = say(phone, "open notepad then maximize notepad then scroll down")
    report(pc, poll(pc)["job"])
    second = poll(pc)["job"]
    assert second["params"] == {"app": "Notepad", "op": "maximize"}
    report(pc, second, "failed", "Notepad has no window to maximize.")
    end = phone.get(f"/tasks/{task['task_id']}").json()
    assert end["status"] == "failed"
    assert [s["status"] for s in end["steps"]] == ["completed", "failed", "skipped"]
    assert poll(pc)["job"] is None


def test_unverified_result_is_uncertain(world):
    phone, pc, _, _ = world
    poll(pc)
    task = say(phone, "scroll down in notepad")
    report(pc, poll(pc)["job"], "unverified", "Scrolled Notepad, but its position could not be read.")
    assert phone.get(f"/tasks/{task['task_id']}").json()["status"] == "uncertain"


def test_results_are_bound_to_device_account_and_single_use(world):
    phone, pc, device, _ = world
    poll(pc)
    say(phone, "open notepad")
    other = device("other")
    assert poll(other)["job"] is None
    job = poll(pc)["job"]
    assert poll(pc)["job"] is None
    assert report(phone, job).status_code == 404
    assert report(other, job).status_code == 404
    assert report(pc, job, "completed").status_code == 422
    assert report(pc, job).status_code == 200
    assert report(pc, job).status_code == 404


def test_jobs_expire_without_pretending(world):
    phone, pc, _, now = world
    poll(pc)
    task = say(phone, "open notepad")
    now[0] += 11
    late = phone.get(f"/tasks/{task['task_id']}").json()
    assert late["status"] == "failed" and "Nothing ran" in late["summary"]
    assert poll(pc)["job"] is None

    task = say(phone, "open notepad")
    job = poll(pc)["job"]
    now[0] += 61
    lost = phone.get(f"/tasks/{task['task_id']}").json()
    assert lost["status"] == "uncertain" and "Check the PC" in lost["summary"]
    assert report(pc, job).status_code == 404


def test_cancel_before_and_during_a_run(world):
    phone, pc, _, _ = world
    poll(pc)
    task = say(phone, "open notepad")
    phone.post(f"/tasks/{task['task_id']}/cancel")
    assert poll(pc) == {"job": None, "stop": False, "permitted": True}

    task = say(phone, "open notepad then maximize notepad")
    job = poll(pc)["job"]
    stopping = phone.post(f"/tasks/{task['task_id']}/cancel").json()
    assert stopping["status"] == "cancelled" and "may have partly run" in stopping["summary"]
    assert poll(pc)["stop"] is True
    report(pc, job)
    end = phone.get(f"/tasks/{task['task_id']}").json()
    assert end["status"] == "cancelled" and end["steps"][0]["status"] == "completed"
    assert poll(pc)["job"] is None


def test_restart_does_not_replay(world, tmp_path):
    phone, pc, _, _ = world
    poll(pc)
    task = say(phone, "open notepad")
    fresh = create_app(VayuConfig(data_dir=tmp_path)).state.vayu
    assert fresh.orchestrator.tasks[task["task_id"]].status.value == "uncertain"
    assert not fresh.tools.desktop._jobs


@pytest.mark.parametrize("mode", ["ask", "plan", "research"])
def test_other_modes_never_reach_the_pc(world, mode):
    phone, pc, _, _ = world
    poll(pc)
    say(phone, "open notepad", mode=mode)
    assert poll(pc)["job"] is None


@pytest.mark.parametrize(
    "text",
    ["open powershell", "open command prompt", "close task manager", "open bitwarden",
     "click Pay in edge", 'type "x" in registry editor', "click Off in settings"],
)
def test_blocked_targets(world, text):
    phone, pc, _, _ = world
    poll(pc)
    assert say(phone, text)["status"] == "blocked"
    assert poll(pc)["job"] is None


@pytest.mark.parametrize(
    ("text", "action", "params"),
    [
        ("open the calculator app on my pc", "open_app", {"app": "Calculator"}),
        ("switch to paint", "desktop_window", {"app": "Paint", "op": "focus"}),
        ("snap notepad to the left", "desktop_window", {"app": "Notepad", "op": "left"}),
        ("close notepad", "desktop_close", {"app": "Notepad"}),
        ("scroll up 5 times in notepad", "desktop_scroll",
         {"app": "Notepad", "direction": "up", "amount": 5}),
        ("click the Save button in notepad", "desktop_click", {"app": "Notepad", "control": "Save"}),
        ("write hello world in notepad", "desktop_type", {"app": "Notepad", "text": "hello world"}),
        ("notepad kholo", "open_app", {"app": "Notepad"}),
        ("calculator ko band karo", "desktop_close", {"app": "Calculator"}),
        ("notepad mein neeche scroll karo", "desktop_scroll",
         {"app": "Notepad", "direction": "down", "amount": 3}),
        ('type " and more" in notepad', "desktop_type", {"app": "Notepad", "text": " and more"}),
        ("notepad mein hello likho", "desktop_type", {"app": "Notepad", "text": "hello"}),
        ("notepad mein Save par click karo", "desktop_click", {"app": "Notepad", "control": "Save"}),
        ("नोटपैड खोलो", "open_app", {"app": "Notepad"}),
        ("कैलकुलेटर बंद करो", "desktop_close", {"app": "Calculator"}),
        ("नोटपैड में नमस्ते लिखो", "desktop_type", {"app": "Notepad", "text": "नमस्ते"}),
        ("నోట్‌ప్యాడ్ తెరువు", "open_app", {"app": "Notepad"}),
        ("కాలిక్యులేటర్ ఓపెన్ చెయ్యి", "open_app", {"app": "Calculator"}),
        ("నోట్‌ప్యాడ్‌లో కిందికి స్క్రోల్ చెయ్యి", "desktop_scroll",
         {"app": "Notepad", "direction": "down", "amount": 3}),
        ("నోట్‌ప్యాడ్‌లో నమస్తే టైప్ చెయ్యి", "desktop_type", {"app": "Notepad", "text": "నమస్తే"}),
    ],
)
def test_intents(text, action, params):
    proposal = actions.parse(text, {}, text)
    assert proposal is not None and (proposal.action_type, proposal.parameters) == (action, params)


@pytest.mark.parametrize("text", ["write note buy milk in town", "list events", "what is 2+2"])
def test_other_commands_are_left_alone(text):
    assert actions.parse(text, {}, text) is None


def test_scroll_without_an_app_asks_which_one(world):
    phone, *_ = world
    assert "Say which app" in say(phone, "scroll down")["summary"]


def test_only_the_owner_can_grant_pc_control(world):
    *_, device, _ = world
    other = device("other")
    assert other.patch("/permissions/desktop.control", json={"granted": True}).status_code == 403


def test_windows_client_origin_can_pair(world):
    phone, *_ = world
    assert phone.get("/tasks", headers={"Origin": "http://tauri.localhost"}).status_code == 200
    assert phone.get("/tasks", headers={"Origin": "https://tauri.localhost"}).status_code == 200
    assert phone.get("/tasks", headers={"Origin": "tauri://localhost"}).status_code == 200
    denied = phone.get("/tasks", headers={"Origin": "https://evil.example"})
    assert denied.status_code == 403
    assert denied.json()["detail"] == "origin_denied"
