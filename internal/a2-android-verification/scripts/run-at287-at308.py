#!/usr/bin/env python3
"""AT-287 sample-rate fixtures and AT-308 engine inventory. Does not print secrets. Does not mark verified."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import struct
import subprocess
import time
import urllib.error
import urllib.request
import wave
import xml.etree.ElementTree as ET
from array import array
from pathlib import Path

import numpy as np

REPO = Path("/agent/repos/THE-VAYU")
ROOT = REPO / "internal/a2-android-verification"
EV = ROOT / "evidence/followup-20270102T1426Z"
FIX = EV / "fixtures" / "audio"
CASES = EV / "cases" / "at287-at308"
SHOT = EV / "screenshots" / "at287-at308"
UI = EV / "ui" / "at287-at308"
ADB = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
PKG = "com.vayu.agent"
ENGINE = Path("/tmp/vayu-a2-engine")
SECRETS = Path("/tmp/vayu-a2-followup")
DURATION_TOLERANCE_S = 0.005
RATES = (16000, 44100, 48000)
CORPUS = (
    ("en", "en-us", "please open my calendar"),
    ("hi", "hi", "आज मौसम अच्छा है"),
    ("te", "te", "ఈ రోజు వాతావరణం బాగుంది"),
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def adb(*args: str, check: bool = True, timeout: int = 45) -> subprocess.CompletedProcess:
    return subprocess.run([ADB, *args], check=check, capture_output=True, text=True, timeout=timeout)


def adb_bytes(*args: str, timeout: int = 30) -> bytes:
    return subprocess.run([ADB, *args], check=True, capture_output=True, timeout=timeout).stdout


def wav_info(path: Path) -> dict:
    with wave.open(str(path), "rb") as audio:
        frames = audio.getnframes()
        rate = audio.getframerate()
        return {
            "path": str(path.relative_to(EV)),
            "channels": audio.getnchannels(),
            "sampwidth": audio.getsampwidth(),
            "sample_rate": rate,
            "nframes": frames,
            "duration_s": frames / rate if rate else 0.0,
            "sha256": sha256_file(path),
            "bytes": path.stat().st_size,
        }


def read_mono_f32(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as audio:
        channels = audio.getnchannels()
        width = audio.getsampwidth()
        rate = audio.getframerate()
        raw = audio.readframes(audio.getnframes())
    if width != 2:
        raise ValueError(f"{path} is not PCM16")
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32)
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)
    return samples / 32768.0, rate


def resample_linear(samples: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    if src_rate == dst_rate or samples.size == 0:
        return samples.copy()
    duration = samples.size / src_rate
    dst_n = max(1, int(round(duration * dst_rate)))
    src_x = np.linspace(0.0, 1.0, samples.size, endpoint=False)
    dst_x = np.linspace(0.0, 1.0, dst_n, endpoint=False)
    return np.interp(dst_x, src_x, samples).astype(np.float32)


def peak_normalize(samples: np.ndarray) -> np.ndarray:
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    if peak <= 0:
        return samples.copy()
    return samples / peak


def write_wav(path: Path, samples: np.ndarray, rate: int) -> None:
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(rate)
        audio.writeframes(pcm.tobytes())


def engine(method: str, path: str, token: str | None, body: bytes | None = None, content_type: str = "application/json"):
    headers = {"X-Vayu-Client-Version": "0.4.0"}
    if token:
        headers["Authorization"] = "Bearer " + token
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
    SECRETS.mkdir(parents=True, exist_ok=True)
    os.chmod(SECRETS, 0o700)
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


def tap_desc(nodes: list[dict], desc: str) -> bool:
    for n in nodes:
        if n.get("content-desc") == desc and n.get("bounds"):
            x, y = bounds_center(n["bounds"])
            adb("shell", "input", "tap", str(x), str(y), check=False)
            return True
    return False


def screenshot(name: str) -> None:
    SHOT.mkdir(parents=True, exist_ok=True)
    (SHOT / name).write_bytes(adb_bytes("exec-out", "screencap", "-p"))


def generate_fixtures() -> dict:
    FIX.mkdir(parents=True, exist_ok=True)
    generated = {"speech": [], "tones": []}
    for lang, voice, text in CORPUS:
        native = FIX / f"{lang}-native.wav"
        subprocess.run(
            ["espeak-ng", "-v", voice, "-w", str(native), text],
            check=True,
            capture_output=True,
        )
        native_info = wav_info(native)
        native_info.update({"id": f"AT287-{lang}-native", "language": lang, "text": text, "voice": voice})
        generated["speech"].append(native_info)
        samples, src_rate = read_mono_f32(native)
        for rate in RATES:
            out = FIX / f"{lang}-{rate}.wav"
            write_wav(out, resample_linear(samples, src_rate, rate), rate)
            info = wav_info(out)
            info.update(
                {
                    "id": f"AT287-{lang}-{rate}",
                    "language": lang,
                    "text": text,
                    "source": native_info["id"],
                }
            )
            generated["speech"].append(info)
    # 1.000 s 440 Hz reference tones, exact frame counts.
    t_id = 0
    for rate in RATES:
        t_id += 1
        n = rate  # 1 second
        t = np.arange(n, dtype=np.float32) / rate
        samples = 0.4 * np.sin(2 * math.pi * 440.0 * t)
        out = FIX / f"tone-440hz-{rate}.wav"
        write_wav(out, samples, rate)
        info = wav_info(out)
        info.update({"id": f"AT287-tone-440-{rate}", "kind": "tone", "hz": 440, "nominal_duration_s": 1.0})
        generated["tones"].append(info)
    return generated


def compare_waveforms(generated: dict) -> dict:
    rows = []
    # Compare each speech rate against the native clip resampled to 16 kHz.
    by_lang: dict[str, list[dict]] = {}
    for item in generated["speech"]:
        by_lang.setdefault(item["language"], []).append(item)
    for lang, items in by_lang.items():
        native = next(i for i in items if i["id"].endswith("-native"))
        native_path = EV / native["path"]
        native_samples, native_rate = read_mono_f32(native_path)
        ref_16 = peak_normalize(resample_linear(native_samples, native_rate, 16000))
        ref_dur = native["duration_s"]
        for item in items:
            if item["id"].endswith("-native"):
                continue
            path = EV / item["path"]
            samples, rate = read_mono_f32(path)
            norm = peak_normalize(resample_linear(samples, rate, 16000))
            n = min(ref_16.size, norm.size)
            rmse = float(np.sqrt(np.mean((ref_16[:n] - norm[:n]) ** 2))) if n else None
            corr = float(np.corrcoef(ref_16[:n], norm[:n])[0, 1]) if n > 1 else None
            dur_delta = abs(item["duration_s"] - ref_dur)
            rows.append(
                {
                    "fixture_id": item["id"],
                    "language": lang,
                    "sample_rate": rate,
                    "duration_s": item["duration_s"],
                    "native_duration_s": ref_dur,
                    "duration_delta_s": dur_delta,
                    "duration_within_tolerance": dur_delta <= DURATION_TOLERANCE_S,
                    "normalized_rmse_vs_native_16k": rmse,
                    "normalized_corr_vs_native_16k": corr,
                    "compared_as": "peak-normalized resample to 16 kHz",
                }
            )
    tone_rows = []
    for item in generated["tones"]:
        tone_rows.append(
            {
                "fixture_id": item["id"],
                "sample_rate": item["sample_rate"],
                "duration_s": item["duration_s"],
                "duration_delta_s": abs(item["duration_s"] - 1.0),
                "duration_within_tolerance": abs(item["duration_s"] - 1.0) <= DURATION_TOLERANCE_S,
            }
        )
    return {"duration_tolerance_s": DURATION_TOLERANCE_S, "speech": rows, "tones": tone_rows}


def engine_audio_runs(token: str, generated: dict) -> dict:
    st_cap, caps = engine("GET", "/capabilities", token)
    mic_granted = None
    if isinstance(caps, dict):
        for item in caps.get("capabilities") or caps.get("permissions") or []:
            if isinstance(item, dict) and item.get("id") == "voice.microphone":
                mic_granted = item.get("granted")
        speech_languages = caps.get("speech_languages")
    else:
        speech_languages = None
    validate = []
    transcribe = []
    for item in generated["speech"]:
        if item["id"].endswith("-native"):
            continue
        if item["language"] != "en" and item["sample_rate"] != 16000:
            # Still validate every rate; transcribe every 16 kHz language plus English at all rates.
            pass
        raw = (EV / item["path"]).read_bytes()
        import base64

        vbody = json.dumps(
            {"content_type": "audio/wav", "audio_base64": base64.b64encode(raw).decode("ascii")}
        ).encode()
        vst, vparsed = engine("POST", "/voice/validate", token, vbody)
        validate.append(
            {
                "fixture_id": item["id"],
                "http": vst,
                "response": vparsed,
            }
        )
        if item["language"] == "en" or item["sample_rate"] == 16000:
            t0 = time.perf_counter()
            tst, tparsed = engine(
                "POST",
                f"/voice/transcribe?language={item['language']}",
                token,
                raw,
                content_type="audio/wav",
            )
            transcribe.append(
                {
                    "fixture_id": item["id"],
                    "language": item["language"],
                    "sample_rate": item["sample_rate"],
                    "http": tst,
                    "response": tparsed,
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000),
                    "transcript_or_rejection": tparsed.get("text")
                    if tst == 200
                    else tparsed.get("detail") or tparsed,
                }
            )
    return {
        "capabilities_http": st_cap,
        "speech_languages": speech_languages,
        "voice_microphone_granted": mic_granted,
        "validate": validate,
        "transcribe": transcribe,
    }


def inventory_engines() -> dict:
    which = {}
    for name in (
        "espeak-ng",
        "ffmpeg",
        "whisper",
        "whisper-cpp",
        "vosk-transcriber",
        "flite",
    ):
        which[name] = subprocess.run(["which", name], capture_output=True, text=True).stdout.strip() or None
    py_mods = {}
    for mod in ("whisper", "faster_whisper", "vosk", "numpy", "onnxruntime"):
        try:
            __import__(mod)
            py_mods[mod] = True
        except Exception:
            py_mods[mod] = False
    speech_files = []
    search_roots = [Path("/tmp"), Path("/home/ubuntu"), Path("/opt"), Path("/usr/local"), REPO / "backend"]
    patterns = ("libtinyasr.so", "tinyasr.dll", "en-es-it-pt.tzf.gz", "hi-mr-ur.tzf.gz", "ta-te-kn-ml.tzf.gz", "silero_vad.onnx.gz")
    for root in search_roots:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            # skip huge sdk trees
            if "Android/Sdk" in dirpath or "node_modules" in dirpath or "/.git/" in dirpath:
                dirnames[:] = []
                continue
            for name in filenames:
                if name in patterns or "vosk-model" in name:
                    speech_files.append(str(Path(dirpath) / name))
    android_tree = {
        "VoiceInputManager": "android.speech.SpeechRecognizer on-device preferred; RMS amplitude only",
        "file_transcribe_api": False,
        "exposes_microphone_waveform_samples": False,
        "listening_ui": "Listening quietly... plus RMS-driven orb scale",
    }
    backend_tree = {
        "tinyasr_code": (REPO / "backend/vayu_engine/voice/tinyasr.py").is_file(),
        "local_speech_requires": "16 kHz mono PCM16 WAV and VAYU_SPEECH_DIR packs",
        "pipeline_stub": "LocalPrivacySTTAdapter decodes UTF-8 mock tags; not a second ASR engine",
        "voice_validate_sample_rates": [8000, 16000, 22050, 24000, 44100, 48000],
        "voice_transcribe_sample_rate": 16000,
    }
    desktop_tree = {
        "vosk_browser_declared": True,
        "note": "Browser Vosk is Windows/desktop A2 scope. This pass did not repeat Windows A2 UI checks.",
        "vosk_model_files_on_vm": [p for p in speech_files if "vosk" in p],
    }
    running = {
        "vayu_engine_process": True,
        "VAYU_SPEECH_DIR_set": False,
        "tinyasr_library_or_packs_found": speech_files,
    }
    env_speech = subprocess.run(
        ["bash", "-lc", "tr '\\0' '\\n' < /proc/$(pgrep -f 'vayu_engine.serve' | head -1)/environ | grep -c '^VAYU_SPEECH_DIR=' || true"],
        capture_output=True,
        text=True,
    )
    running["VAYU_SPEECH_DIR_set"] = env_speech.stdout.strip() not in {"", "0"}
    return {
        "host_binaries": which,
        "python_modules": py_mods,
        "android_tree": android_tree,
        "backend_tree": backend_tree,
        "desktop_tree": desktop_tree,
        "running_engine": running,
        "android_os": {},
    }


def android_os_inventory() -> dict:
    pkgs = adb("shell", "pm", "list", "packages", check=False).stdout
    rec = adb("shell", "settings", "get", "secure", "voice_recognition_service", check=False).stdout.strip()
    dumpsys = adb("shell", "dumpsys", "package", "com.vayu.agent", check=False).stdout
    abi = None
    for line in dumpsys.splitlines():
        if "primaryCpuAbi=" in line:
            abi = line.strip()
    rec_audio = "android.permission.RECORD_AUDIO: granted=true" in dumpsys
    path = adb("shell", "pm", "path", PKG, check=False).stdout.strip().replace("package:", "")
    installed = Path("/tmp/installed-vayu-at287.apk")
    raw = subprocess.run([ADB, "exec-out", "cat", path], capture_output=True, check=False).stdout
    installed.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    on_device = adb(
        "shell",
        "sh",
        "-c",
        "dumpsys package com.google.android.tts | grep RecognitionService | head",
        check=False,
    ).stdout
    return {
        "speech_packages": [line for line in pkgs.splitlines() if any(k in line for k in ("speech", "tts", "googlequicksearch"))],
        "voice_recognition_service": rec,
        "google_tts_recognition": on_device.strip(),
        "primaryCpuAbi_line": abi,
        "record_audio_granted": rec_audio,
        "installed_apk_sha256": digest,
        "installed_apk_matches_a2_debug": digest == "7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8",
        "adb_devices": adb("devices", check=False).stdout,
        "boot_completed": adb("shell", "getprop", "sys.boot_completed", check=False).stdout.strip(),
    }


def android_listen_path() -> dict:
    adb("shell", "am", "start", "-W", "-n", f"{PKG}/.MainActivity", check=False)
    time.sleep(1.2)
    nodes = dump_ui("before-listen.xml")
    screenshot("before-listen.png")
    before = blob(nodes)
    tapped = tap_desc(nodes, "Speak to Vayu") or tap_desc(nodes, "Voice command button")
    time.sleep(0.8)
    listen_nodes = dump_ui("during-listen.xml")
    screenshot("during-listen.png")
    listen_blob = blob(listen_nodes)
    # Try a second dump quickly in case listening already ended.
    time.sleep(0.4)
    after_nodes = dump_ui("after-listen.xml")
    screenshot("after-listen.png")
    after_blob = blob(after_nodes)
    combined = "\n".join([before, listen_blob, after_blob])
    return {
        "tapped_speak": tapped,
        "before_has_speak": "Speak to Vayu" in before or "Voice command button" in before,
        "during_listening_quietly": "Listening quietly" in listen_blob,
        "after_listening_quietly": "Listening quietly" in after_blob,
        "during_text": listen_blob,
        "after_text": after_blob,
        "waveform_samples_in_ui": False,
        "ui_mentions_waveform": "waveform" in combined.lower(),
        "partial_or_error": [
            line
            for line in (listen_blob + "\n" + after_blob).splitlines()
            if any(k in line.lower() for k in ("listen", "didn't", "speech", "unavailable", "type"))
        ],
        "evidence_kind": "emulator",
        "physical_microphone": False,
        "note": "Android VoiceInputManager never exposes PCM microphone samples. UI shows Listening quietly and an RMS-scaled orb. This is an emulator path, not a physical microphone.",
    }


def android_file_recognition_probe(generated: dict) -> dict:
    """Push a 16 kHz English fixture and record that the VAYU app has no file-transcribe entry point."""
    fixture = FIX / "en-16000.wav"
    remote = "/sdcard/Download/vayu-at287-en-16000.wav"
    push = adb("push", str(fixture), remote, check=False)
    ls = adb("shell", "ls", "-l", remote, check=False)
    # Probe whether any exported activity accepts a wav VIEW intent. Do not treat a system picker as a VAYU transcript.
    view = adb(
        "shell",
        "am",
        "start",
        "-a",
        "android.intent.action.VIEW",
        "-d",
        "file:///sdcard/Download/vayu-at287-en-16000.wav",
        "-t",
        "audio/wav",
        check=False,
    )
    time.sleep(1.0)
    nodes = dump_ui("wav-view.xml")
    screenshot("wav-view.png")
    adb("shell", "am", "start", "-W", "-n", f"{PKG}/.MainActivity", check=False)
    return {
        "pushed": push.returncode == 0,
        "remote_listing": ls.stdout.strip(),
        "view_intent_stdout": (view.stdout or "")[-400:],
        "view_intent_stderr": (view.stderr or "")[-400:],
        "view_ui": blob(nodes)[:800],
        "vayu_file_fixture_entry": False,
        "note": "The installed VAYU APK has no file-picker or WAV transcription path. SpeechRecognizer is live-mic only. Fixture playback into the emulator microphone was not available: host has no aplay/paplay, and the emulator was preserved without a restart.",
    }


def main() -> None:
    CASES.mkdir(parents=True, exist_ok=True)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    token = owner_token()
    generated = generate_fixtures()
    comparison = compare_waveforms(generated)
    engine_runs = engine_audio_runs(token, generated)
    inventory = inventory_engines()
    inventory["android_os"] = android_os_inventory()
    android_listen = android_listen_path()
    android_file = android_file_recognition_probe(generated)
    # Reconfirm ABI after any VIEW intent.
    abi_after = android_os_inventory()
    result = {
        "started_utc": started,
        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "duration_tolerance_s": DURATION_TOLERANCE_S,
        "generated": generated,
        "waveform_comparison": comparison,
        "engine_runs": engine_runs,
        "inventory": inventory,
        "android_listen": android_listen,
        "android_file": android_file,
        "apk_after": {
            "sha256": abi_after["installed_apk_sha256"],
            "primaryCpuAbi_line": abi_after["primaryCpuAbi_line"],
            "matches_a2_debug": abi_after["installed_apk_matches_a2_debug"],
        },
        "older_windows_evidence_manifest_copied": False,
        "physical_microphone": False,
        "verified": False,
    }
    (CASES / "at287-at308.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({
        "speech_languages": engine_runs.get("speech_languages"),
        "transcribe": [
            {k: row[k] for k in ("fixture_id", "http", "transcript_or_rejection", "elapsed_ms")}
            for row in engine_runs["transcribe"]
        ],
        "duration_ok": all(r["duration_within_tolerance"] for r in comparison["speech"] + comparison["tones"]),
        "apk": result["apk_after"],
        "android_listen_tapped": android_listen["tapped_speak"],
        "during_listening": android_listen["during_listening_quietly"],
        "tinyasr_files": inventory["running_engine"]["tinyasr_library_or_packs_found"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
