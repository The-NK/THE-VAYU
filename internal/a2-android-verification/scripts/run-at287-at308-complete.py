#!/usr/bin/env python3
"""Complete AT-287/AT-308 after the first fixture pass. No secrets printed. Never marks verified."""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
import wave
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

REPO = Path("/agent/repos/THE-VAYU")
EV = REPO / "internal/a2-android-verification/evidence/followup-20270102T1426Z"
FIX = EV / "fixtures" / "audio"
CASES = EV / "cases" / "at287-at308"
SHOT = EV / "screenshots" / "at287-at308"
UI = EV / "ui" / "at287-at308"
ADB = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
PKG = "com.vayu.agent"
ENGINE = Path("/tmp/vayu-a2-engine")
SECRETS = Path("/tmp/vayu-a2-followup")
RATES = (16000, 44100, 48000)


def adb(*args: str, check: bool = True, timeout: int = 45) -> subprocess.CompletedProcess:
    return subprocess.run([ADB, *args], check=check, capture_output=True, text=True, timeout=timeout)


def adb_bytes(*args: str, timeout: int = 30) -> bytes:
    return subprocess.run([ADB, *args], check=True, capture_output=True, timeout=timeout).stdout


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_short_tone(path: Path, rate: int, seconds: float = 0.12) -> dict:
    n = int(round(rate * seconds))
    t = np.arange(n, dtype=np.float32) / rate
    samples = (0.3 * np.sin(2 * math.pi * 440.0 * t) * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(rate)
        audio.writeframes(samples.tobytes())
    with wave.open(str(path), "rb") as audio:
        frames = audio.getnframes()
        info = {
            "id": f"AT287-validate-tone-{rate}",
            "path": str(path.relative_to(EV)),
            "sample_rate": audio.getframerate(),
            "channels": audio.getnchannels(),
            "nframes": frames,
            "duration_s": frames / audio.getframerate(),
            "sha256": sha256_file(path),
            "bytes": path.stat().st_size,
            "purpose": "short clip sized for /voice/validate audio_base64 max_length 12000",
        }
    return info


def engine(method: str, path: str, token: str, body: bytes | None = None, content_type: str = "application/json"):
    headers = {
        "Authorization": "Bearer " + token,
        "X-Vayu-Client-Version": "0.4.0",
    }
    if body is not None:
        headers["Content-Type"] = content_type
    req = urllib.request.Request("http://127.0.0.1:8420" + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                parsed = {"raw": raw[:200]}
            return r.status, parsed
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            parsed = {"raw": raw[:200]}
        return e.code, parsed


def owner_token() -> str:
    path = SECRETS / "owner.session"
    if path.exists():
        token = path.read_text().strip()
        st, _ = engine("GET", "/capabilities", token)
        if st == 200:
            return token
    pairing_key = (ENGINE / "pairing.key").read_text().strip()
    req = urllib.request.Request(
        "http://127.0.0.1:8420/pair",
        data=b"{}",
        headers={
            "Authorization": "Bearer " + pairing_key,
            "Content-Type": "application/json",
            "X-Vayu-Client-Version": "0.4.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=12) as r:
        payload = json.loads(r.read().decode())
    token = payload["token"]
    path.write_text(token)
    os.chmod(path, 0o600)
    return token


def dump_ui(name: str) -> list[dict]:
    UI.mkdir(parents=True, exist_ok=True)
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml", check=False, timeout=20)
    dest = UI / name
    pull = adb("pull", "/sdcard/ui.xml", str(dest), check=False)
    if pull.returncode != 0 or not dest.exists():
        dest.write_text("<hierarchy/>")
    try:
        root = ET.parse(dest).getroot()
    except ET.ParseError:
        dest.write_text("<hierarchy/>")
        root = ET.parse(dest).getroot()
    return [dict(n.attrib) for n in root.iter("node")]


def blob(nodes: list[dict]) -> str:
    parts = []
    for n in nodes:
        if n.get("text"):
            parts.append(n["text"])
        if n.get("content-desc"):
            parts.append(n["content-desc"])
    return "\n".join(parts)


def bounds_center(bounds: str) -> tuple[int, int]:
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", bounds))
    return (x1 + x2) // 2, (y1 + y2) // 2


def tap_xy(x: int, y: int) -> None:
    adb("shell", "input", "tap", str(x), str(y), check=False)


def tap_match(nodes: list[dict], *, text: str | None = None, desc: str | None = None) -> bool:
    for n in nodes:
        if text is not None and n.get("text") != text:
            continue
        if desc is not None and n.get("content-desc") != desc:
            continue
        if text is None and desc is None:
            continue
        if n.get("bounds"):
            tap_xy(*bounds_center(n["bounds"]))
            return True
    return False


def screenshot(name: str) -> None:
    SHOT.mkdir(parents=True, exist_ok=True)
    (SHOT / name).write_bytes(adb_bytes("exec-out", "screencap", "-p"))


def mic_permission(token: str) -> dict | None:
    st, parsed = engine("GET", "/permissions", token)
    if st != 200 or not isinstance(parsed, list):
        return {"http": st, "body": parsed}
    for item in parsed:
        if item.get("permission_id") == "voice.microphone" or item.get("id") == "voice.microphone":
            return item
    return {"http": st, "missing": True, "ids": [i.get("permission_id") or i.get("id") for i in parsed]}


def grant_engine_mic(token: str) -> dict:
    before = mic_permission(token)
    st, parsed = engine(
        "PATCH",
        "/permissions/voice.microphone",
        token,
        json.dumps({"granted": True}).encode(),
    )
    after = mic_permission(token)
    return {"before": before, "patch_http": st, "patch": parsed, "after": after}


def transcribe_fixtures(token: str) -> list[dict]:
    rows = []
    for lang in ("en", "hi", "te"):
        for rate in RATES:
            path = FIX / f"{lang}-{rate}.wav"
            raw = path.read_bytes()
            t0 = time.perf_counter()
            st, parsed = engine(
                "POST",
                f"/voice/transcribe?language={lang}",
                token,
                raw,
                content_type="audio/wav",
            )
            rows.append(
                {
                    "fixture_id": f"AT287-{lang}-{rate}",
                    "language": lang,
                    "sample_rate": rate,
                    "http": st,
                    "response": parsed,
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000),
                    "transcript_or_rejection": parsed.get("text") if st == 200 else parsed.get("detail") or parsed,
                    "evidence_kind": "engine stand-in",
                }
            )
    return rows


def validate_short(token: str, shorts: list[dict]) -> list[dict]:
    rows = []
    for item in shorts:
        raw = (EV / item["path"]).read_bytes()
        encoded = base64.b64encode(raw).decode("ascii")
        body = json.dumps({"content_type": "audio/wav", "audio_base64": encoded}).encode()
        st, parsed = engine("POST", "/voice/validate", token, body)
        rows.append(
            {
                "fixture_id": item["id"],
                "bytes": item["bytes"],
                "base64_len": len(encoded),
                "http": st,
                "response": parsed,
            }
        )
    # Also record that the longer AT-287 speech fixtures exceed /voice/validate.
    long_raw = (FIX / "en-16000.wav").read_bytes()
    long_b64 = base64.b64encode(long_raw).decode("ascii")
    st, parsed = engine(
        "POST",
        "/voice/validate",
        token,
        json.dumps({"content_type": "audio/wav", "audio_base64": long_b64}).encode(),
    )
    rows.append(
        {
            "fixture_id": "AT287-en-16000",
            "bytes": len(long_raw),
            "base64_len": len(long_b64),
            "http": st,
            "response": parsed,
            "note": "Speech fixture exceeds /voice/validate audio_base64 max_length 12000 and request body limit 16384.",
        }
    )
    return rows


def toggle_safety_mic(enable: bool) -> dict:
    adb("shell", "am", "start", "-W", "-n", f"{PKG}/.MainActivity", check=False)
    time.sleep(0.8)
    nodes = dump_ui("complete-before-safety.xml")
    if not tap_match(nodes, text="Safety"):
        tap_xy(972, 2270)
    time.sleep(0.8)
    nodes = dump_ui("complete-safety.xml")
    screenshot("complete-safety.png")
    target = None
    mic_bounds = None
    for n in nodes:
        if n.get("text") == "Microphone & Voice":
            mic_bounds = n.get("bounds")
            break
    if mic_bounds:
        _, y1, _, y2 = map(int, re.findall(r"\d+", mic_bounds))
        mid_y = (y1 + y2) // 2
        for n in nodes:
            if n.get("checkable") == "true" and n.get("bounds"):
                _x1, cy1, _x2, cy2 = map(int, re.findall(r"\d+", n["bounds"]))
                if abs(((cy1 + cy2) // 2) - mid_y) < 90:
                    target = n
                    break
    before = target.get("checked") if target else None
    want = "true" if enable else "false"
    if target and before != want:
        tap_xy(*bounds_center(target["bounds"]))
        time.sleep(0.8)
        nodes = dump_ui("complete-safety-mic.xml")
        screenshot("complete-safety-mic.png")
        for n in nodes:
            if n.get("checkable") == "true" and n.get("bounds") and mic_bounds:
                _x1, cy1, _x2, cy2 = map(int, re.findall(r"\d+", n["bounds"]))
                _, y1, _, y2 = map(int, re.findall(r"\d+", mic_bounds))
                if abs(((cy1 + cy2) // 2) - ((y1 + y2) // 2)) < 90:
                    target = n
                    break
    return {
        "mic_row_found": mic_bounds is not None,
        "checked_before": before,
        "checked_after": target.get("checked") if target else None,
        "blob": blob(nodes)[:500],
    }


def android_listen() -> dict:
    nodes = dump_ui("complete-pre-home.xml")
    if not tap_match(nodes, text="Vayu"):
        tap_xy(108, 2270)
    time.sleep(0.9)
    home = dump_ui("complete-home.xml")
    screenshot("complete-home.png")
    tapped = tap_match(home, desc="Speak to Vayu") or tap_match(home, desc="Voice command button")
    time.sleep(0.7)
    during = dump_ui("complete-during-listen.xml")
    screenshot("complete-during-listen.png")
    during_blob = blob(during)
    time.sleep(1.2)
    after = dump_ui("complete-after-listen.xml")
    screenshot("complete-after-listen.png")
    after_blob = blob(after)
    # Stop if still listening.
    if "Listening" in during_blob or "Listening" in after_blob:
        tap_match(after, desc="Listening") or tap_match(during, text="Stop")
        time.sleep(0.4)
    combined = during_blob + "\n" + after_blob
    transcript_lines = [
        line
        for line in combined.splitlines()
        if line.startswith('"') or "Didn't catch" in line or "unavailable" in line.lower() or "Enable microphone" in line
    ]
    return {
        "home_blob": blob(home)[:700],
        "tapped_speak": tapped,
        "during_blob": during_blob[:700],
        "after_blob": after_blob[:700],
        "during_listening_quietly": "Listening quietly" in during_blob,
        "after_listening_quietly": "Listening quietly" in after_blob,
        "transcript_or_rejection_lines": transcript_lines,
        "waveform_samples_exposed": False,
        "ui_has_pcm_waveform": False,
        "evidence_kind": "emulator",
        "physical_microphone": False,
        "note": "VoiceInputManager surfaces RMS amplitude to scale the orb. It never returns PCM microphone samples. Listening UI is emulator-only, not a physical microphone result.",
    }


def apk_confirm() -> dict:
    dumpsys = adb("shell", "dumpsys", "package", PKG, check=False).stdout
    abi = next((line.strip() for line in dumpsys.splitlines() if "primaryCpuAbi=" in line), None)
    path = adb("shell", "pm", "path", PKG, check=False).stdout.strip().replace("package:", "")
    raw = subprocess.run([ADB, "exec-out", "cat", path], capture_output=True, check=False).stdout
    digest = hashlib.sha256(raw).hexdigest()
    return {
        "primaryCpuAbi_line": abi,
        "sha256": digest,
        "matches_a2_debug": digest == "7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8",
        "boot_completed": adb("shell", "getprop", "sys.boot_completed", check=False).stdout.strip(),
        "adb": adb("devices", check=False).stdout,
    }


def main() -> None:
    CASES.mkdir(parents=True, exist_ok=True)
    prior_path = CASES / "at287-at308.json"
    prior = json.loads(prior_path.read_text())
    token = owner_token()
    shorts = [write_short_tone(FIX / f"validate-tone-{rate}.wav", rate) for rate in RATES]
    grant = grant_engine_mic(token)
    validate = validate_short(token, shorts)
    transcribe = transcribe_fixtures(token)
    st_cap, caps = engine("GET", "/capabilities", token)
    mic_toggle = toggle_safety_mic(True)
    listen = android_listen()
    apk = apk_confirm()
    complete = {
        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "short_validate_fixtures": shorts,
        "engine_mic_grant": grant,
        "capabilities_http": st_cap,
        "speech_languages": caps.get("speech_languages") if isinstance(caps, dict) else None,
        "validate": validate,
        "transcribe": transcribe,
        "android_mic_toggle": mic_toggle,
        "android_listen": listen,
        "apk": apk,
        "verified": False,
        "physical_microphone": False,
    }
    prior["complete"] = complete
    prior_path.write_text(json.dumps(prior, indent=2, ensure_ascii=False) + "\n")
    (CASES / "at287-at308-complete.json").write_text(json.dumps(complete, indent=2, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {
                "speech_languages": complete["speech_languages"],
                "mic_after": grant.get("after"),
                "validate": [{"id": r["fixture_id"], "http": r["http"], "detail": r["response"]} for r in validate],
                "transcribe": [
                    {"id": r["fixture_id"], "http": r["http"], "result": r["transcript_or_rejection"], "ms": r["elapsed_ms"]}
                    for r in transcribe
                ],
                "android_mic": mic_toggle,
                "listen_tapped": listen["tapped_speak"],
                "during_listening": listen["during_listening_quietly"],
                "listen_lines": listen["transcript_or_rejection_lines"],
                "apk": apk,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
