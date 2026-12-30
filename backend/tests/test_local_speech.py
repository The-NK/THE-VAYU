"""Local speech: installed packs, isolation, permission, limits, and spoken PC commands."""

from __future__ import annotations

import io
import json
import secrets
import subprocess
import threading
import wave

import pytest
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.desktop import actions
from vayu_engine.voice import local_speech, tinyasr


def recording(seconds=0.5, rate=16000, channels=1):
    out = io.BytesIO()
    with wave.open(out, "wb") as audio:
        audio.setparams((channels, 2, rate, 0, "NONE", ""))
        audio.writeframes(bytes(int(seconds * rate) * 2 * channels))
    return out.getvalue()


@pytest.fixture
def folder(tmp_path):
    path = tmp_path / "speech"
    path.mkdir()
    for name in (local_speech._LIBRARY, tinyasr.VAD, "hi-mr-ur.tzf.gz"):
        (path / name).write_bytes(b"x")
    return path


@pytest.fixture
def world(tmp_path, folder, monkeypatch):
    key = secrets.token_urlsafe(32)
    monkeypatch.setenv("VAYU_PAIRING_KEY", key)
    app = create_app(VayuConfig(data_dir=tmp_path / "data", speech_dir=folder))
    client = TestClient(app)
    token = client.post("/pair", headers={"Authorization": f"Bearer {key}"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    client.patch("/permissions/voice.microphone", json={"granted": True})
    return client, app


def send(client, raw, language="hi", **headers):
    return client.post(
        f"/voice/transcribe?language={language}",
        content=raw,
        headers={"Content-Type": "audio/wav", **headers},
    )


def test_only_installed_languages_are_offered(folder):
    assert local_speech.LocalSpeech(None).languages() == []
    assert local_speech.LocalSpeech(folder).languages() == ["hi"]
    (folder / tinyasr.VAD).unlink()
    assert local_speech.LocalSpeech(folder).languages() == []


def test_recognition_runs_apart_without_engine_secrets(world, monkeypatch):
    client, _ = world
    seen = {}

    def run(command, **options):
        seen.update(options, command=command)
        return subprocess.CompletedProcess(command, 0, json.dumps({"text": "नोटपैड खोलो."}))

    monkeypatch.setattr(local_speech.subprocess, "run", run)
    raw = recording()
    reply = send(client, raw)
    assert reply.status_code == 200
    assert reply.json()["text"] == "नोटपैड खोलो."
    assert seen["input"] == raw and seen["command"][-1] == "-"
    assert not [name for name in seen["env"] if name.startswith("VAYU")]
    assert client.get("/tasks").json() == []


def test_permission_pairing_and_language_are_checked_first(world, monkeypatch):
    client, _ = world
    monkeypatch.setattr(local_speech.subprocess, "run", lambda *a, **k: pytest.fail("ran"))
    assert send(client, recording(), "te").status_code == 409
    assert send(client, recording(), "../x").status_code == 422
    assert send(client, recording(), Authorization="Bearer nope").status_code == 401
    client.patch("/permissions/voice.microphone", json={"granted": False})
    assert send(client, recording()).status_code == 403


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"not audio",
        recording(rate=44100),
        recording(channels=2),
        recording(seconds=0),
        recording()[:-1],
    ],
)
def test_bad_recordings_never_reach_the_recogniser(world, monkeypatch, raw):
    client, _ = world
    monkeypatch.setattr(local_speech.subprocess, "run", lambda *a, **k: pytest.fail("ran"))
    assert send(client, raw).status_code == 422


def test_thirty_seconds_is_the_limit_and_other_routes_keep_theirs(world, monkeypatch):
    client, _ = world
    monkeypatch.setattr(local_speech.LocalSpeech, "_run", lambda *a: "ok")
    assert send(client, recording(30)).status_code == 200
    assert send(client, recording(31)).status_code == 413
    assert client.post("/commands", content=recording(1)).status_code == 413


@pytest.mark.parametrize(
    "problem",
    [
        subprocess.CalledProcessError(134, "x", output=b"private words"),
        subprocess.TimeoutExpired("x", 1, output=b"private words"),
        OSError("private words"),
    ],
)
def test_a_crashed_recogniser_leaves_the_engine_running(world, monkeypatch, problem):
    client, _ = world

    def run(*args, **options):
        raise problem

    monkeypatch.setattr(local_speech.subprocess, "run", run)
    reply = send(client, recording())
    assert reply.status_code == 502 and "private" not in reply.text
    assert client.get("/tasks").status_code == 200


def test_stop_and_other_requests_work_during_recognition(world, monkeypatch):
    client, _ = world
    started, release = threading.Event(), threading.Event()

    def run(*args):
        started.set()
        assert release.wait(10)
        return "done"

    monkeypatch.setattr(local_speech.LocalSpeech, "_run", run)
    replies = []
    with client:
        worker = threading.Thread(target=lambda: replies.append(send(client, recording())))
        worker.start()
        assert started.wait(10)
        assert client.get("/tasks").status_code == 200
        release.set()
        worker.join(10)
    assert replies[0].json()["text"] == "done"


def test_words_join_as_marked_and_drop_only_a_stray_quote():
    said = [{"text": "తెర"}, {"text": "వండి", "join": True}, {"text": ".'", "join": True}]
    assert tinyasr.text(said) == "తెరవండి."
    assert tinyasr.text([{"text": "say"}, {"text": "'hello.'"}]) == "say 'hello.'"
    assert tinyasr.text([]) == ""


@pytest.mark.parametrize(
    "heard,action,app",
    [
        ("Not pad खोलो.", "open_app", "Notepad"),
        ("Note pad open करो.", "open_app", "Notepad"),
        ("नॉट पेड़ खोलो.", "open_app", "Notepad"),
        ("Calculator close करो.", "desktop_close", "Calculator"),
        ("Not pad में नीचे scroll करो.", "desktop_scroll", "Notepad"),
        ("నోట్ పేడు తెరవండి.", "open_app", "Notepad"),
        ("నోట్ ప్యాడు ఓపెన్ చేయండి.", "open_app", "Notepad"),
        ("నోట్ ప్యాడ్లో కిందికి స్క్రోల్ చేయండి.", "desktop_scroll", "Notepad"),
        ("నోట్ ప్యాడ్ మాక్సిమజ్ చేయండి.", "desktop_window", "Notepad"),
        ("నోట్ క్యాడ్ తెరవండి.", "open_app", "Notepad"),
        ("కాలికు లీటర్ తెరవండి.", "open_app", "Calculator"),
        ("Open Notepad++", "open_app", "Notepad++"),
        ("Open Visual Studio Code", "open_app", "Visual Studio Code"),
    ],
)
def test_recogniser_spellings_reach_the_right_app(heard, action, app):
    proposal = actions.parse(heard, {}, heard)
    assert (proposal.action_type, proposal.target_app) == (action, app)


@pytest.mark.parametrize("name", ["कैलेंडर", "नोट्स", "पेटीएम", "क्रोम", "క్యాలెండర్", "ప్రింటర్", "పవర్ పాయింట్"])
def test_other_apps_are_never_pulled_into_a_known_one(name):
    assert actions._app(name) == name
