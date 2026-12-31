"""Two windows side by side: request, choice, correction, approval, lost replies, revocation, Undo.

`FakePC` stands in for the Windows side and counts every move separately from what the
engine reports. The real window work is covered by the live tests in `desktop/src-tauri`.
"""

from __future__ import annotations

import itertools
import secrets

import pytest
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.desktop import layout as layouts
from vayu_engine.safety.policy_engine import PolicyEngine, PolicyVerdict

TELUGU = "చదువుకోవడానికి విండోస్ సర్దు"


class FakePC:
    """Windows with a position, a counter for every write, and one-use names for them."""

    def __init__(self, client, windows):
        self.client = client
        self.run_id = secrets.token_hex(16)
        self.where = {name: "middle" for name in windows}
        self.start = dict(self.where)
        self.app = windows
        self.tokens: dict[str, str] = {}
        self.moves = dict.fromkeys(windows, 0)
        self.restores = dict.fromkeys(windows, 0)
        self.receipts: dict[str, str] = {}

    def poll(self):
        return self.client.post(
            "/desktop/poll", json={"enabled": True, "pc_id": self.run_id}
        ).json()["job"]

    def run(self, job):
        params, step = job["params"], job["step_id"]
        if job["action"] == "desktop_look":
            self.tokens = {secrets.token_hex(16): name for name in self.where}
            kinds = {"browser": ("Microsoft Edge",), "notes": ("Notepad",)}
            seen = [
                {"window": token, "target": i, "app": self.app[name], "where": self.where[name]}
                for i, target in enumerate(params["targets"])
                for token, name in self.tokens.items()
                if self.app[name] in kinds.get(target, (target,))
            ]
            return {
                "outcome": "done",
                "detail": "Looked.",
                "seen": {"screen": 1, "screens": 1, "windows": seen},
            }
        if job["action"] == "desktop_place":
            name = self.tokens.get(params["window"])
            kept = params.get("keep") or []
            if name is None or step in self.receipts or any(token not in self.tokens for token in kept):
                return {"outcome": "failed", "detail": "Review it again."}
            self.where[name] = params["side"]
            self.moves[name] += 1
            self.receipts[step] = name
            return {"outcome": "done", "detail": "Moved."}
        name = self.receipts.get(params["step"])
        if job["action"] == "desktop_check":
            if name is None:
                return {"outcome": "failed", "detail": "It never ran.", "code": "not_run"}
            return {"outcome": "done", "detail": f"{params['app']} was moved."}
        if name is None:
            return {"outcome": "failed", "detail": "No record."}
        if self.where[name] in ("left", "right"):
            self.where[name] = self.start[name]
            self.restores[name] += 1
            return {"outcome": "done", "detail": f"Put {params['app']} back.", "code": "put_back"}
        kept = f"You moved {params['app']}, so it stays."
        return {"outcome": "done", "detail": kept, "code": "kept"}

    def reply(self, job, result):
        return self.client.post(f"/desktop/jobs/{job['job_id']}/result", json=result)

    def step(self):
        job = self.poll()
        if job:
            assert self.reply(job, self.run(job)).status_code == 200
        return job


@pytest.fixture
def world(tmp_path, monkeypatch):
    key = secrets.token_urlsafe(32)
    monkeypatch.setenv("VAYU_PAIRING_KEY", key)
    app = create_app(VayuConfig(data_dir=tmp_path))
    now = [1000.0]
    app.state.vayu.tools.desktop._clock = lambda: now[0]

    def device():
        client = TestClient(app)
        paired = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()
        client.headers["Authorization"] = f"Bearer {paired['token']}"
        client.device_id = paired["device_id"]
        return client

    phone = device()
    phone.patch("/permissions/desktop.control", json={"granted": True})

    def pc(**windows):
        fake = FakePC(device(), windows or {"edge": "Microsoft Edge", "notes": "Notepad"})
        fake.poll()
        return fake

    return phone, pc, device, now, app


def say(client, text, **extra):
    return client.post(
        "/commands", json={"text": text, "device": "android", **extra}
    ).json()


def get(client, task):
    return client.get(f"/tasks/{task['task_id']}").json()


def approve(client, task):
    return client.post(
        f"/tasks/{task['task_id']}/confirm",
        json={
            "approved": True,
            "approval_id": task["approval_id"],
            "approval_digest": task["approval_digest"],
            "plan_version": task["plan_version"],
        },
    )


def review(phone, pc, text=TELUGU):
    task = say(phone, text)
    assert pc.step()["action"] == "desktop_look"
    return get(phone, task)


def test_a_window_closed_after_review_moves_nothing(world):
    phone, make_pc, *_ = world
    pc = make_pc(edge="Microsoft Edge", notes="Notepad", other="Notepad")
    task = review(phone, pc, "Set up my study space")
    notes = task["layout"]["targets"][1]
    if task["approval_id"] is None:
        task = phone.patch(
            f"/tasks/{task['task_id']}/plan",
            json={"parameters": {"window": notes["choices"][0]["window"]}},
        ).json()
    assert approve(phone, task).status_code == 200
    chosen = task["steps"][2]["proposal"]["parameters"]["window"]
    assert chosen in task["steps"][1]["proposal"]["parameters"]["keep"]
    # The chosen notes window closes after the review. A new window with the same app is not that window.
    gone = pc.tokens.pop(chosen)
    del pc.where[gone]
    pc.where["replacement"] = "middle"
    pc.app["replacement"] = "Notepad"
    pc.moves["replacement"] = 0
    pc.restores["replacement"] = 0
    job = pc.step()
    assert job["action"] == "desktop_place"
    done = get(phone, task)
    assert done["status"] == "failed"
    assert pc.moves["edge"] == 0 and pc.moves["replacement"] == 0
    assert pc.where["edge"] == "middle"


def test_telugu_request_corrected_approved_and_undone(world):
    phone, make_pc, *_ = world
    pc = make_pc()
    first = review(phone, pc)
    assert first["status"] == "awaiting_confirmation"
    assert first["summary"] == (
        "Microsoft Edgeను కుడివైపు, Notepadను ఎడమవైపు ఉంచాలా? మిగతా విండోలు అలాగే ఉంటాయి."
    )
    fixed = say(phone, "నోట్స్ కుడివైపు పెట్టు")
    assert fixed["task_id"] == first["task_id"] and fixed["plan_version"] == 2
    assert fixed["approval_id"] != first["approval_id"]
    assert [s["proposal"]["parameters"].get("side") for s in fixed["steps"]] == [None, "left", "right"]
    assert approve(phone, first).status_code == 409
    assert pc.moves == {"edge": 0, "notes": 0}

    assert approve(phone, fixed).status_code == 200
    pc.step()
    assert get(phone, fixed)["status"] == "executing"
    pc.step()
    done = get(phone, fixed)
    assert done["status"] == "completed" and done["undoable"]
    assert done["summary"] == "Microsoft Edgeను ఎడమవైపు ఉంచాను. Notepadను కుడివైపు ఉంచాను."
    assert pc.where == {"edge": "left", "notes": "right"} and pc.moves == {"edge": 1, "notes": 1}

    # The person moves Notepad afterwards. Undo must leave that alone.
    pc.where["notes"] = "minimized"
    undo = phone.post(f"/tasks/{done['task_id']}/undo", json={}).json()
    assert [s["proposal"]["target_app"] for s in undo["steps"]] == ["Notepad", "Microsoft Edge"]
    pc.step()
    pc.step()
    undone = get(phone, undo)
    assert undone["status"] == "completed"
    assert undone["summary"] == (
        "తర్వాత మీరే Notepadను కదిపారు. అది అలాగే ఉంటుంది. Microsoft Edgeను మళ్లీ పాత చోట ఉంచాను."
    )
    assert pc.where == {"edge": "middle", "notes": "minimized"}
    assert pc.restores == {"edge": 1, "notes": 0}
    assert not get(phone, done)["undoable"]
    assert phone.post(f"/tasks/{done['task_id']}/undo", json={}).status_code == 409


@pytest.mark.parametrize(
    ("ask", "edit", "question"),
    [
        ("Set up my study space", "Put Notes on the right instead", "Will my editor stay where it is?"),
        (TELUGU, "నోట్స్ కుడివైపు పెట్టు", "నా ఎడిటర్ అలాగే ఉంటుందా?"),
        ("Study kosam windows sardhu", "Notes right lo pettu", "Naa editor alage untundaa?"),
        ("पढ़ाई के लिए विंडो सजाओ", "नोट्स दाईं तरफ़ रखो", "मेरा एडिटर वहीं रहेगा?"),
        ("Padhai ke liye windows lagao", "Notes right mein rakho", "Mera editor wahin rahega?"),
    ],
)
def test_every_written_form_of_the_study_request(world, ask, edit, question):
    phone, make_pc, *_ = world
    pc = make_pc()
    first = review(phone, pc, ask)
    assert first["status"] == "awaiting_confirmation", first["summary"]
    asked = say(phone, question)
    assert asked["task_id"] == first["task_id"] and "Notepad" in asked["note"]
    same = ("plan_version", "approval_id", "approval_digest", "approval_expires_at", "summary")
    assert [asked[k] for k in same] == [first[k] for k in same]
    fixed = say(phone, edit)
    assert fixed["plan_version"] == 2 and fixed["note"] is None
    assert [t["side"] for t in fixed["layout"]["targets"]] == ["left", "right"]


@pytest.mark.parametrize(
    "text",
    [
        "don't put notes on the right",
        "notes not on the right",
        "नोट्स दाईं तरफ़ नहीं रखो",
        "నోట్స్ కుడివైపు కాదు",
        "put notes on the left or the right",
        "put notes right and browser right",
        "put the essay on the right",
        "don't choose the notes window on the right",
        "కుడివైపున్న నోట్స్ విండో వద్దు",
        "दाईं तरफ़ की नोट्स विंडो मत चुनो",
        "yes",
        "ok do it",
    ],
)
def test_words_that_are_not_a_clear_correction_change_nothing(world, text):
    phone, make_pc, *_ = world
    pc = make_pc()
    first = review(phone, pc)
    say(phone, text)
    now = get(phone, first)
    assert (now["plan_version"], now["approval_id"]) == (1, first["approval_id"])
    assert pc.poll() is None and not any(pc.moves.values())


@pytest.mark.parametrize(
    ("choose", "move"),
    [
        ("Choose the Notes window on the right", "Move the selected Notes window to the right"),
        ("కుడివైపున్న Notes విండోని ఎంచుకో", "ఎంచుకున్న Notes విండోని కుడివైపుకు జరుపు"),
        ("Right lo unna Notes window select cheyyi", "Select chesina Notes window ni right ki jarupu"),
        ("दाईं तरफ़ की Notes विंडो चुनो", "चुनी हुई Notes विंडो दाईं तरफ़ ले जाओ"),
        ("Right waali Notes window chuno", "Selected Notes window ko right mein le jao"),
    ],
)
def test_choosing_the_window_on_the_right_is_not_moving_it_there(world, choose, move):
    phone, make_pc, *_ = world
    pc = make_pc(edge="Microsoft Edge", one="Notepad", two="Notepad")
    pc.where |= {"one": "left", "two": "right"}
    names = lambda task: [pc.tokens[t["chosen"]["window"]] for t in task["layout"]["targets"]]
    sides = lambda task: [t["side"] for t in task["layout"]["targets"]]
    asked = review(phone, pc)

    # Nothing is selected yet, so "the selected window" can't be moved.
    say(phone, move)
    assert get(phone, asked)["plan_version"] == asked["plan_version"]

    chosen = say(phone, choose)
    assert (names(chosen), sides(chosen)) == (["edge", "two"], ["right", "left"])
    left = phone.patch(
        f"/tasks/{asked['task_id']}/plan",
        json={"parameters": {"window": next(k for k, v in pc.tokens.items() if v == "one")}},
    ).json()
    assert names(left) == ["edge", "one"] and left["approval_id"] != chosen["approval_id"]
    moved = say(phone, move)
    assert (names(moved), sides(moved)) == (["edge", "one"], ["left", "right"])
    again = say(phone, choose)
    assert (names(again), sides(again)) == (["edge", "two"], ["left", "right"])
    assert len({t["approval_id"] for t in (chosen, left, moved, again)}) == 4
    assert approve(phone, moved).status_code == 409
    assert not any(pc.moves.values())


def test_pointing_at_no_single_window_keeps_the_question(world):
    phone, make_pc, *_ = world
    pc = make_pc(edge="Microsoft Edge", one="Notepad", two="Notepad")
    task = review(phone, pc)
    same = say(phone, "the one on the right")
    assert same["task_id"] == task["task_id"] and "just one window" in same["note"]
    assert same["approval_id"] is None and same["layout"]["targets"][1]["chosen"] is None


def test_swap_and_naming_both_sides(world):
    phone, make_pc, *_ = world
    review(phone, make_pc())
    for text, sides in [
        ("swap sides", ["left", "right"]),
        ("notes left browser right", ["right", "left"]),
        ("no, Microsoft Edge on the left", ["left", "right"]),
    ]:
        assert [t["side"] for t in say(phone, text)["layout"]["targets"]] == sides


def test_several_windows_wait_for_a_choice(world):
    phone, make_pc, *_ = world
    pc = make_pc(edge="Microsoft Edge", one="Notepad", two="Notepad")
    task = review(phone, pc)
    assert task["approval_id"] is None and len(task["steps"]) == 1
    old = [c["window"] for c in task["layout"]["targets"][1]["choices"]]
    assert len(old) == 2
    labels = [c["label"] for c in task["layout"]["targets"][1]["choices"]]
    assert labels == ["Notepad · మధ్యలో · ముందు నుంచి 1", "Notepad · మధ్యలో · ముందు నుంచి 2"]
    assert approve(phone, task).status_code in (409, 422)
    path = f"/tasks/{task['task_id']}/plan"

    # A newer look renames the windows, so an old choice points at nothing.
    fresh = review(phone, pc)
    assert get(phone, task)["status"] == "cancelled"
    fresh_path = f"/tasks/{fresh['task_id']}/plan"
    assert phone.patch(fresh_path, json={"parameters": {"window": old[1]}}).status_code == 400
    assert phone.patch(path, json={"parameters": {"window": old[1]}}).status_code == 400

    chosen = say(phone, "రెండోది")
    assert chosen["approval_id"] and chosen["layout"]["targets"][1]["chosen"]["window"]
    assert not any(pc.moves.values())
    approve(phone, chosen)
    pc.step()
    pc.step()
    assert pc.moves == {"edge": 1, "one": 0, "two": 1}


def test_no_matching_window_moves_nothing(world):
    phone, make_pc, *_ = world
    pc = make_pc(edge="Microsoft Edge")
    task = review(phone, pc, "set up my study space")
    assert task["status"] == "failed" and "No notes window is open" in task["summary"]


def test_two_named_apps(world):
    phone, make_pc, *_ = world
    pc = make_pc(paint="Paint", notes="Notepad")
    task = review(phone, pc, "put Notepad on the left and Paint on the right")
    assert task["summary"].startswith("Move Notepad to the left half and Paint to the right half?")
    bad = say(phone, "put Notepad on the left and Paint on the left")
    assert bad["status"] == "failed" and "its own side" in bad["summary"]


def test_one_window_never_fills_both_sides(world):
    phone, make_pc, *_ = world
    task = review(phone, make_pc(notes="Notepad"), "put notes on the left and Notepad on the right")
    assert task["status"] == "failed"


def test_double_approval_and_duplicate_result_count_once(world):
    phone, make_pc, *_ = world
    pc = make_pc()
    task = review(phone, pc)
    assert approve(phone, task).status_code == 200
    assert approve(phone, task).status_code == 400
    job = pc.poll()
    result = pc.run(job)
    assert pc.reply(job, result).status_code == 200
    assert pc.reply(job, result).status_code == 404
    pc.step()
    assert pc.moves == {"edge": 1, "notes": 1}


def test_stop_between_the_two_moves_keeps_the_first_and_can_undo_it(world):
    phone, make_pc, *_ = world
    pc = make_pc()
    task = review(phone, pc)
    approve(phone, task)
    pc.step()
    stopped = phone.post(f"/tasks/{task['task_id']}/cancel").json()
    assert stopped["status"] == "cancelled" and stopped["undoable"]
    assert stopped["summary"].startswith("Microsoft Edgeను కుడివైపు ఉంచాను.")
    assert pc.poll() is None
    say(phone, "undo")
    pc.step()
    assert pc.poll() is None
    assert pc.moves == {"edge": 1, "notes": 0} and pc.restores == {"edge": 1, "notes": 0}


@pytest.mark.parametrize("ran", [True, False])
def test_a_lost_reply_is_checked_and_never_repeated(world, ran):
    phone, make_pc, _, now, _ = world
    pc = make_pc()
    task = review(phone, pc)
    approve(phone, task)
    job = pc.poll()
    result = pc.run(job) if ran else None
    now[0] += 61
    lost = get(phone, task)
    assert lost["status"] == "uncertain" and not lost["undoable"]
    assert phone.post(f"/tasks/{task['task_id']}/undo", json={}).status_code == 409
    if ran:
        assert pc.reply(job, result).status_code == 404

    # Nobody collects the first check, so the move stays uncertain instead of "failed".
    pc.poll()
    phone.post(f"/tasks/{task['task_id']}/verify")
    now[0] += 21
    assert get(phone, task)["status"] == "uncertain"

    pc.poll()
    phone.post(f"/tasks/{task['task_id']}/verify")
    asked = pc.poll()
    assert asked["action"] == "desktop_check" and asked["age_ms"] >= 82_000
    pc.reply(asked, pc.run(asked))
    known = get(phone, task)
    assert known["status"] == "failed" and known["undoable"] is ran
    first = "Microsoft Edgeను కుడివైపు ఉంచాను." if ran else "Microsoft Edgeను కదపలేదు."
    assert known["summary"] == f"{first} Notepadను కదపలేదు."
    assert pc.poll() is None and pc.moves == {"edge": int(ran), "notes": 0}


def test_turning_pc_control_off_between_the_moves_reads_as_a_stop(world):
    phone, make_pc, _, now, _ = world
    pc = make_pc()
    task = review(phone, pc)
    approve(phone, task)
    job = pc.poll()
    now[0] += 1
    pc.client.post("/desktop/poll", json={"enabled": False})
    pc.reply(job, pc.run(job))
    ended = get(phone, task)
    assert ended["status"] == "cancelled" and ended["undoable"]
    assert [s["status"] for s in ended["steps"]] == ["completed", "completed", "cancelled"]
    assert "PC control ఆపారు" in ended["summary"]
    pc.poll()
    assert pc.poll() is None and pc.moves == {"edge": 1, "notes": 0}
    # Work asked for after that is not blamed on the old Stop.
    pc.client.post("/desktop/poll", json={"enabled": False})
    now[0] += 1
    assert "isn’t connected" in say(phone, "set up my study space")["summary"]


def test_a_refused_check_leaves_the_result_uncertain(world):
    phone, make_pc, _, now, _ = world
    pc = make_pc()
    task = review(phone, pc)
    approve(phone, task)
    pc.poll()
    now[0] += 61
    pc.poll()
    phone.post(f"/tasks/{task['task_id']}/verify")
    pc.reply(pc.poll(), {"outcome": "failed", "detail": "The PC is locked."})
    assert get(phone, task)["status"] == "uncertain"


@pytest.mark.parametrize("when", ["review", "approved", "running"])
def test_revoking_the_phone_ends_what_it_asked_for(world, when):
    phone, make_pc, device, *_ = world
    pc, owner = make_pc(), device()
    task = review(phone, pc)
    if when != "review":
        approve(phone, task)
    job = pc.poll() if when == "running" else None
    assert owner.delete(f"/devices/{phone.device_id}").status_code == 200
    ended = get(owner, task)
    assert ended["status"] == "cancelled" and ended["approval_id"] is None
    if job:
        assert pc.client.post("/desktop/poll", json={"enabled": True}).json()["stop"] is True
        pc.reply(job, pc.run(job))
    assert pc.poll() is None
    assert sum(pc.moves.values()) == (1 if job else 0)
    assert approve(phone, task).status_code == 401
    assert approve(owner, task).status_code in (400, 422)


def test_revoking_the_device_that_approved_ends_it_too(world):
    phone, make_pc, device, *_ = world
    pc, second, owner = make_pc(), device(), device()
    task = review(phone, pc)
    approve(second, task)
    owner.delete(f"/devices/{second.device_id}")
    assert get(phone, task)["status"] == "cancelled" and pc.poll() is None


def test_an_unrelated_device_can_go_without_stopping_work(world):
    phone, make_pc, device, *_ = world
    pc, other = make_pc(), device()
    task = review(phone, pc)
    phone.delete(f"/devices/{other.device_id}")
    assert get(phone, task)["status"] == "awaiting_confirmation"


@pytest.mark.parametrize("mode", ["ask", "plan", "research"])
def test_other_modes_do_not_even_look(world, mode):
    phone, make_pc, *_ = world
    pc = make_pc()
    say(phone, "set up my study space", mode=mode)
    assert pc.poll() is None


def test_plan_mode_can_continue_in_agent_mode(world):
    phone, make_pc, *_ = world
    pc = make_pc()
    task = say(phone, "set up my study space", mode="plan")
    phone.post(f"/tasks/{task['task_id']}/execute", json={})
    pc.step()
    assert get(phone, task)["approval_id"]


def test_job_age_counts_from_the_approval_not_from_the_step(world):
    phone, make_pc, _, now, _ = world
    pc = make_pc()
    task = review(phone, pc)
    now[0] += 5
    pc.poll()
    approve(phone, task)
    now[0] += 1
    first = pc.poll()
    assert first["age_ms"] == 1000
    now[0] += 2
    pc.reply(first, pc.run(first))
    assert pc.poll()["age_ms"] == 3000


def test_a_resent_correction_is_not_an_error(world):
    phone, make_pc, *_ = world
    review(phone, make_pc())
    body = {"text": "నోట్స్ కుడివైపు పెట్టు", "device": "android"}
    replies = [phone.post("/commands", json=body, headers={"Idempotency-Key": "k1"}) for _ in range(2)]
    assert [r.status_code for r in replies] == [200, 200]
    assert [r.json()["plan_version"] for r in replies] == [2, 2]
    body["text"] = "swap"
    assert phone.post("/commands", json=body, headers={"Idempotency-Key": "k1"}).status_code == 409


def test_malformed_window_lists_are_refused(world):
    phone, make_pc, *_ = world
    pc = make_pc()
    say(phone, TELUGU)
    job = pc.poll()
    good = pc.run(job)
    window = good["seen"]["windows"][0]
    for bad in (
        {**good, "seen": None},
        {**good, "seen": {**good["seen"], "windows": [{**window, "title": "Secret essay"}]}},
        {**good, "seen": {**good["seen"], "windows": [{**window, "window": "0x1234"}]}},
        {**good, "seen": {**good["seen"], "windows": [{**window, "target": 2}]}},
    ):
        assert pc.reply(job, bad).status_code == 422
    assert pc.reply(job, good).status_code == 200


def lose_first_move(phone, pc, now):
    """The first window moves, and the PC's reply never arrives."""
    task = review(phone, pc)
    approve(phone, task)
    pc.run(pc.poll())
    now[0] += 61
    pc.poll()
    return task


def test_revoking_the_device_that_tapped_undo_or_run_ends_it(world):
    phone, make_pc, device, *_ = world
    pc, second, third = make_pc(), device(), device()
    task = review(phone, pc)
    approve(phone, task)
    pc.step(), pc.step()
    undo = second.post(f"/tasks/{task['task_id']}/undo", json={}).json()
    phone.delete(f"/devices/{second.device_id}")
    assert get(phone, undo)["status"] == "cancelled" and pc.poll() is None
    assert not any(pc.restores.values()) and get(phone, task)["undoable"]

    plan = say(phone, "move Notepad to the left", mode="plan")
    silent = third.post(f"/tasks/{plan['task_id']}/execute", json={})
    assert silent.status_code == 409
    assert silent.json()["detail"] == "handoff_required"
    assert third.post(f"/tasks/{plan['task_id']}/execute", json={"handoff": True}).json()["status"] == "executing"
    phone.delete(f"/devices/{third.device_id}")
    assert pc.poll() is None


def test_revoking_the_device_that_changed_a_plan_ends_it(world):
    phone, make_pc, device, *_ = world
    pc, second = make_pc(), device()
    task = review(phone, pc)
    second.patch(f"/tasks/{task['task_id']}/plan", json={"step_index": 1, "parameters": {"side": "left"}})
    phone.delete(f"/devices/{second.device_id}")
    assert get(phone, task)["status"] == "cancelled"


def test_only_the_pc_that_moved_a_window_can_say_what_happened(world):
    phone, make_pc, _, now, _ = world
    one = make_pc()
    task = lose_first_move(phone, one, now)
    now[0] += 11
    two = make_pc()
    after = phone.post(f"/tasks/{task['task_id']}/verify").json()
    assert two.poll() is None
    assert after["status"] == "uncertain" and not after["checking"]
    assert after["summary"] == "మీ PC నుంచి జవాబు రాలేదు. Microsoft Edge కదిలి ఉండవచ్చు. PCలో చూడండి."
    # Even with both on, the question goes to the right one.
    one.poll(), two.poll()
    assert phone.post(f"/tasks/{task['task_id']}/verify").json()["checking"]
    assert two.poll() is None
    one.step()
    after = get(phone, task)
    assert after["steps"][1]["status"] == "completed" and after["undoable"] and not after["checking"]


def test_a_pc_that_signed_in_again_still_answers_for_its_own_moves(world):
    phone, make_pc, device, now, _ = world
    pc = make_pc()
    task = lose_first_move(phone, pc, now)
    phone.delete(f"/devices/{pc.client.device_id}")
    pc.client = device()
    pc.poll()
    phone.post(f"/tasks/{task['task_id']}/verify")
    pc.step()
    assert get(phone, task)["undoable"]
    phone.post(f"/tasks/{task['task_id']}/undo", json={})
    pc.step()
    assert pc.restores == {"edge": 1, "notes": 0}

    # Vayu was closed and opened again, so nothing on that PC remembers the move.
    task = lose_first_move(phone, pc, now)
    pc.run_id = secrets.token_hex(16)
    pc.poll()
    assert not phone.post(f"/tasks/{task['task_id']}/verify").json()["checking"]
    assert pc.poll() is None and get(phone, task)["status"] == "uncertain"


def test_a_second_pc_never_gets_the_moves_or_the_undo(world):
    phone, make_pc, _, now, _ = world
    one = make_pc()
    task = review(phone, one)
    now[0] += 11
    two = make_pc()
    assert "isn’t connected" in approve(phone, task).json()["summary"]
    assert two.poll() is None


def test_an_unanswered_check_never_says_nothing_ran(world):
    phone, make_pc, _, now, _ = world
    pc = make_pc()
    task = lose_first_move(phone, pc, now)
    assert phone.post(f"/tasks/{task['task_id']}/verify").json()["checking"]
    now[0] += 21
    after = get(phone, task)
    assert after["status"] == "uncertain" and not after["checking"]
    assert "Nothing ran" not in after["summary"] and "Microsoft Edge" in after["summary"]


def test_cancel_never_hides_an_uncertain_move(world):
    phone, make_pc, _, now, _ = world
    pc = make_pc()
    task = lose_first_move(phone, pc, now)
    assert phone.post(f"/tasks/{task['task_id']}/cancel").json()["status"] == "uncertain"

    # Stop first, then the reply is lost: the move can still be checked and undone.
    task = review(phone, pc)
    approve(phone, task)
    pc.run(pc.poll())
    phone.post(f"/tasks/{task['task_id']}/cancel")
    now[0] += 61
    pc.poll()
    assert get(phone, task)["status"] == "uncertain"
    phone.post(f"/tasks/{task['task_id']}/verify")
    pc.step()
    after = get(phone, task)
    assert after["status"] == "cancelled" and after["undoable"]
    assert [s["status"] for s in after["steps"]] == ["completed", "completed", "cancelled"]


def test_a_restart_after_stop_leaves_nothing_stopping(world):
    phone, make_pc, _, _, app = world
    pc = make_pc()
    task = review(phone, pc)
    approve(phone, task)
    pc.poll()
    phone.post(f"/tasks/{task['task_id']}/cancel")
    app.state.vayu.orchestrator.recover_interrupted()
    after = get(phone, task)
    assert after["status"] == "uncertain"
    assert [s["status"] for s in after["steps"]] == ["completed", "uncertain", "cancelled"]


@pytest.mark.parametrize(
    "text",
    [
        "open Notepad then set up my study space",
        "set up my study space then type hello in Notepad",
        "put Notepad on the left and Paint on the right then move Calculator to the left",
    ],
)
def test_a_layout_inside_a_longer_command_is_refused_whole(world, text):
    phone, make_pc, *_ = world
    pc = make_pc()
    task = say(phone, text)
    assert task["status"] == "failed" and "on its own" in task["summary"]
    assert pc.poll() is None


@pytest.mark.parametrize(
    ("action", "result"),
    [
        ("look", {"code": "put_back"}),
        ("place", {"code": "put_back"}),
        ("place", {"code": "not_run"}),
        ("place", {"outcome": "failed", "code": "not_run"}),
        ("check", {"outcome": "done", "code": "not_run"}),
        ("check", {"outcome": "done", "code": "kept"}),
        ("undo", {"outcome": "failed", "code": "put_back"}),
    ],
)
def test_a_report_that_does_not_fit_its_job_is_refused(world, action, result):
    phone, make_pc, _, now, _ = world
    pc = make_pc()
    if action == "look":
        task = say(phone, "set up my study space")
    elif action == "check":
        task = lose_first_move(phone, pc, now)
        phone.post(f"/tasks/{task['task_id']}/verify")
    else:
        task = review(phone, pc)
        approve(phone, task)
        if action == "undo":
            pc.step(), pc.step()
            task = phone.post(f"/tasks/{task['task_id']}/undo", json={}).json()
    job, before = pc.poll(), get(phone, task)
    good = pc.run(job)
    assert pc.reply(job, {**good, **result}).status_code == 422
    assert get(phone, task) == before
    # The job is still open, so the honest report counts.
    assert pc.reply(job, good).status_code == 200


def test_an_app_name_can_not_add_lines_to_the_approval(world):
    phone, make_pc, *_ = world
    pc = make_pc()
    say(phone, "set up my study space")
    job = pc.poll()
    result = pc.run(job)
    for name in ("Edge\nApproved", "Edge\u202eevorppA", "Edge\u2028Approved"):
        result["seen"]["windows"][0]["app"] = name
        assert pc.reply(job, result).status_code == 422


@pytest.mark.parametrize(
    "text", ["snap Notepad to the right", "move the Notepad app to the right half", "snap notes right"]
)
def test_a_correction_never_runs_as_its_own_command(world, text):
    phone, make_pc, *_ = world
    pc = make_pc()
    first = review(phone, pc, "set up my study space")
    fixed = say(phone, text)
    assert pc.poll() is None
    assert fixed["task_id"] == first["task_id"] and fixed["approval_id"] != first["approval_id"]
    assert fixed["steps"][2]["proposal"]["parameters"]["side"] == "right"


def test_undo_during_a_review_moves_nothing(world):
    phone, make_pc, *_ = world
    pc = make_pc()
    old = review(phone, pc)
    approve(phone, old)
    pc.step(), pc.step()
    current = review(phone, pc)
    after = say(phone, "undo that")
    assert after["task_id"] == current["task_id"] and after["note"].startswith("This request hasn’t")
    assert after["approval_id"] == current["approval_id"] and pc.poll() is None
    phone.post(f"/tasks/{current['task_id']}/cancel")
    say(phone, "undo that")
    assert pc.step()["action"] == "desktop_unplace"


def test_a_busy_device_never_starves_the_pc_or_another_devices_stop(world):
    phone, make_pc, device, *_ = world
    pc, second = make_pc(), device()
    task = review(phone, pc)
    approve(phone, task)
    codes = {second.get("/tasks").status_code for _ in range(300)}
    assert codes == {200, 429}
    assert pc.step()["action"] == "desktop_place"
    assert phone.post(f"/tasks/{task['task_id']}/cancel").json()["status"] == "cancelled"


def test_policy_never_lets_a_move_through_unasked():
    target = layouts.Target(
        name="notes", side="left", chosen=layouts.Choice(window="a" * 32, app="Notepad", label="")
    )
    decision = PolicyEngine().evaluate(layouts.place_proposal(target, ""))
    assert decision.verdict == PolicyVerdict.REQUIRE_CONFIRMATION
    assert decision.rule_id == "CONFIRM_DESKTOP_INPUT"


def test_side_words_never_overlap():
    words = [set(w) for w in layouts._SIDE_WORDS.values()]
    assert not words[0] & words[1]
    for language, side in itertools.product(layouts.TEXT, layouts.SIDES):
        assert layouts.TEXT[language][side]
    assert len({frozenset(t) for t in layouts.TEXT.values()}) == 1
