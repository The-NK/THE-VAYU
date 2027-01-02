#!/usr/bin/env python3
"""Targeted follow-up retries. Does not print secrets. Does not mark rows verified."""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path("/agent/repos/THE-VAYU")
EV = REPO / "internal/a2-android-verification/evidence/followup-20270102T1426Z"
SHOT = EV / "screenshots" / "retry"
UI = EV / "ui" / "retry"
LOG = EV / "cases" / "retry"
ADB = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
PKG = "com.vayu.agent"
ENGINE = Path("/tmp/vayu-a2-engine")
SECRETS = Path("/tmp/vayu-a2-followup")
OBS: dict = {}


def adb(*args: str, check: bool = True, timeout: int = 45) -> subprocess.CompletedProcess:
    return subprocess.run([ADB, *args], check=check, capture_output=True, text=True, timeout=timeout)


def adb_bytes(*args: str, timeout: int = 30) -> bytes:
    return subprocess.run([ADB, *args], check=True, capture_output=True, timeout=timeout).stdout


def save(name: str, text: str) -> None:
    LOG.mkdir(parents=True, exist_ok=True)
    (LOG / name).write_text(text)


def screenshot(name: str) -> str:
    SHOT.mkdir(parents=True, exist_ok=True)
    path = SHOT / name
    path.write_bytes(adb_bytes("exec-out", "screencap", "-p"))
    return str(path.relative_to(EV))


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


def hide_ime() -> None:
    adb("shell", "input", "keyevent", "111", check=False)
    time.sleep(0.2)


def launch_app() -> None:
    adb("shell", "am", "start", "-W", "-n", f"{PKG}/.MainActivity", check=False)
    time.sleep(1.0)


def record(key: str, value) -> None:
    OBS[key] = value
    LOG.mkdir(parents=True, exist_ok=True)
    (LOG / "retry-obs.json").write_text(json.dumps(OBS, indent=2) + "\n")


def open_tab(name: str) -> list[dict]:
    hide_ime()
    nodes = dump_ui(f"before-tab-{name}.xml")
    if not tap_match(nodes, text=name):
        coords = {
            "Vayu": (108, 2270),
            "Audit": (324, 2270),
            "Memory": (540, 2270),
            "Routines": (756, 2270),
            "Safety": (972, 2270),
        }
        tap_xy(*coords[name])
    time.sleep(0.9)
    return dump_ui(f"tab-{name}.xml")


def toggle_safety_mic(enable: bool) -> dict:
    nodes = open_tab("Safety")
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
        time.sleep(0.7)
        nodes = dump_ui("safety-mic-after.xml")
        for n in nodes:
            if n.get("checkable") == "true" and target and n.get("bounds") == target.get("bounds"):
                target = n
                break
    return {"before": before, "wanted": want, "after": target.get("checked") if target else None}


def stop_orb() -> None:
    adb("shell", "am", "stopservice", "-n", f"{PKG}/.service.VayuFloatingOrbService", check=False)
    adb(
        "shell",
        "am",
        "startservice",
        "-n",
        f"{PKG}/.service.VayuFloatingOrbService",
        "-a",
        "com.vayu.agent.action.STOP_ORB",
        check=False,
    )


def engine(method: str, path: str, token: str, body: dict | None = None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:8420" + path,
        data=data,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "X-Vayu-Client-Version": "0.4.0",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            raw = r.read().decode("utf-8", "replace")
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"raw": raw[:160]}
        return e.code, parsed


def refresh_owner_session() -> str:
    SECRETS.mkdir(parents=True, exist_ok=True)
    os.chmod(SECRETS, 0o700)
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
    path = SECRETS / "owner.session"
    path.write_text(token)
    os.chmod(path, 0o600)
    return token


def case_prep() -> None:
    adb("root", check=False)
    time.sleep(0.6)
    adb("shell", "settings", "put", "system", "font_scale", "1.0", check=False)
    adb("shell", "settings", "delete", "secure", "enabled_accessibility_services", check=False)
    adb("shell", "settings", "put", "secure", "accessibility_enabled", "0", check=False)
    stop_orb()
    adb("shell", "pm", "grant", PKG, "android.permission.RECORD_AUDIO", check=False)
    launch_app()
    record(
        "prep",
        {
            "boot_completed": adb("shell", "getprop", "sys.boot_completed", check=False).stdout.strip(),
            "abi": adb("shell", "getprop", "ro.product.cpu.abi", check=False).stdout.strip(),
            "font_scale": adb("shell", "settings", "get", "system", "font_scale", check=False).stdout.strip(),
            "accessibility_enabled": adb("shell", "settings", "get", "secure", "accessibility_enabled", check=False).stdout.strip(),
            "record_audio": "granted=true"
            in adb("shell", "dumpsys", "package", PKG, check=False).stdout,
            "pid": adb("shell", "pidof", PKG, check=False).stdout.strip(),
        },
    )


def case_listening() -> None:
    mic = toggle_safety_mic(True)
    open_tab("Vayu")
    nodes = dump_ui("listen-pre.xml")
    screenshot("listen-pre.png")
    tapped = tap_match(nodes, desc="Speak to Vayu") or tap_match(nodes, desc="Voice command button")
    frames = []
    listening_seen = False
    for i in range(10):
        time.sleep(0.25)
        shot = screenshot(f"listen-frame-{i}.png")
        frames.append(shot)
    nodes = dump_ui("listen-active.xml")
    screenshot("listen-dump.png")
    listen_blob = blob(nodes)
    listening_seen = "Listening quietly" in listen_blob
    adb("shell", "cmd", "statusbar", "expand-notifications", check=False)
    time.sleep(0.8)
    shade_nodes = dump_ui("listen-shade.xml")
    screenshot("listen-shade.png")
    shade_blob = blob(shade_nodes)
    save("listen-shade-blob.txt", shade_blob)
    adb("shell", "cmd", "statusbar", "collapse", check=False)
    time.sleep(0.4)
    # Stop via in-app control if still listening.
    nodes = dump_ui("listen-before-stop.xml")
    stopped = False
    if "Listening quietly" in blob(nodes):
        stopped = tap_match(nodes, desc="Speak to Vayu") or tap_match(nodes, desc="Voice command button")
        time.sleep(0.8)
    after = dump_ui("listen-after-stop.xml")
    screenshot("listen-after-stop.png")
    record(
        "listening",
        {
            "mic_toggle": mic,
            "speak_tapped": tapped,
            "listening_seen_in_dump": listening_seen,
            "listen_blob": listen_blob[:1500],
            "shade_has_vayu": "Vayu" in shade_blob or "vayu" in shade_blob.lower(),
            "shade_has_stop": "Stop" in shade_blob,
            "shade_blob": shade_blob[:1500],
            "stopped_in_app": stopped,
            "after_blob": blob(after)[:1200],
            "frames": frames,
        },
    )


def case_miduse() -> None:
    open_tab("Vayu")
    nodes = dump_ui("miduse-pre.xml")
    if "Listening quietly" not in blob(nodes):
        tap_match(nodes, desc="Speak to Vayu") or tap_match(nodes, desc="Voice command button")
        time.sleep(0.4)
    screenshot("miduse-listening-attempt.png")
    nodes = dump_ui("miduse-before-ignore.xml")
    before_blob = blob(nodes)
    pid_before = adb("shell", "pidof", PKG, check=False).stdout.strip()
    appops = adb("shell", "appops", "set", PKG, "RECORD_AUDIO", "ignore", check=False)
    time.sleep(0.8)
    screenshot("miduse-after-ignore.png")
    after_nodes = dump_ui("miduse-after-ignore.xml")
    pid_after = adb("shell", "pidof", PKG, check=False).stdout.strip()
    # Restore allow so later voice checks still work.
    adb("shell", "appops", "set", PKG, "RECORD_AUDIO", "allow", check=False)
    adb("shell", "pm", "grant", PKG, "android.permission.RECORD_AUDIO", check=False)
    record(
        "miduse",
        {
            "listening_before": "Listening quietly" in before_blob,
            "pid_before": pid_before,
            "pid_after": pid_after,
            "process_alive": bool(pid_after),
            "after_blob": blob(after_nodes)[:1500],
            "still_listening": "Listening quietly" in blob(after_nodes),
            "appops_stderr": (appops.stderr or "")[-200:],
        },
    )


def case_task_stop() -> None:
    launch_app()
    open_tab("Vayu")
    hide_ime()
    nodes = dump_ui("stop-pre.xml")
    tap_match(nodes, text="Agent")
    time.sleep(0.3)
    nodes = dump_ui("stop-agent.xml")
    tap_match(nodes, text="List events")
    time.sleep(0.4)
    hide_ime()
    nodes = dump_ui("stop-filled.xml")
    screenshot("stop-filled.png")
    tap_match(nodes, desc="Send command")
    frames = []
    stop_tapped = False
    execute_tapped = False
    cancel_seen = False
    applying_seen = False
    for i in range(16):
        time.sleep(0.2)
        screenshot(f"stop-frame-{i}.png")
        nodes = dump_ui(f"stop-frame-{i}.xml")
        b = blob(nodes)
        frames.append({"i": i, "has_stop": bool(re.search(r"(^|\n)Stop(\n|$)", b)), "has_cancel": "Cancel" in b, "has_applying": "Applying" in b, "sample": b[:280]})
        if "Cancel" in b:
            cancel_seen = True
        if "Applying" in b:
            applying_seen = True
        if (not execute_tapped) and tap_match(nodes, text="Run") or False:
            pass
        if not execute_tapped:
            for label in ("Execute", "Confirm", "Apply", "Run plan", "Continue"):
                if tap_match(nodes, text=label):
                    execute_tapped = True
                    time.sleep(0.2)
                    break
        if tap_match(nodes, text="Stop"):
            stop_tapped = True
            screenshot("stop-tapped.png")
            time.sleep(0.8)
            break
    final = dump_ui("stop-final.xml")
    screenshot("stop-final.png")
    record(
        "task_stop",
        {
            "cancel_seen": cancel_seen,
            "applying_seen": applying_seen,
            "execute_tapped": execute_tapped,
            "stop_tapped": stop_tapped,
            "frames": frames,
            "final_blob": blob(final)[:1500],
        },
    )


def accessibility_focus(nodes: list[dict]) -> dict | None:
    for n in nodes:
        if n.get("accessibility-focused") == "true" or n.get("focused") == "true":
            return {
                "text": n.get("text"),
                "desc": n.get("content-desc"),
                "class": n.get("class"),
                "bounds": n.get("bounds"),
                "accessibility_focused": n.get("accessibility-focused"),
                "focused": n.get("focused"),
            }
    return None


def case_talkback() -> None:
    adb(
        "shell",
        "settings",
        "put",
        "secure",
        "enabled_accessibility_services",
        "com.google.android.marvin.talkback/com.google.android.marvin.talkback.TalkBackService",
        check=False,
    )
    adb("shell", "settings", "put", "secure", "accessibility_enabled", "1", check=False)
    time.sleep(2.0)
    launch_app()
    open_tab("Vayu")
    dump = adb("shell", "dumpsys", "accessibility", check=False).stdout
    save("talkback-dumpsys.txt", dump[-8000:])
    trail = []
    labels = []
    for i in range(14):
        nodes = dump_ui(f"talkback-{i}.xml")
        focus = accessibility_focus(nodes)
        label = ""
        if focus:
            label = focus.get("desc") or focus.get("text") or ""
        labels.append(label)
        trail.append({"i": i, "focus": focus, "sample": blob(nodes)[:220]})
        screenshot(f"talkback-{i}.png")
        # TalkBack next: one-finger swipe right.
        adb("shell", "input", "swipe", "180", "1200", "900", "1200", "280", check=False)
        time.sleep(0.7)
    # Safety under TalkBack
    adb("shell", "input", "tap", "972", "2270", check=False)
    time.sleep(1.0)
    safety = dump_ui("talkback-safety.xml")
    screenshot("talkback-safety.png")
    safety_blob = blob(safety)
    # Disable TalkBack cleanly.
    adb("shell", "settings", "delete", "secure", "enabled_accessibility_services", check=False)
    adb("shell", "settings", "put", "secure", "accessibility_enabled", "0", check=False)
    time.sleep(0.6)
    record(
        "talkback",
        {
            "service_dump_mentions_talkback": "talkback" in dump.lower(),
            "labels": labels,
            "unique_nonempty_labels": sorted({x for x in labels if x}),
            "trail": trail,
            "safety_has_grant": "Grant overlay" in safety_blob,
            "safety_has_show_orb": "Show orb" in safety_blob,
            "safety_blob": safety_blob[:1200],
            "accessibility_after": adb("shell", "settings", "get", "secure", "accessibility_enabled", check=False).stdout.strip(),
            "services_after": adb("shell", "settings", "get", "secure", "enabled_accessibility_services", check=False).stdout.strip(),
        },
    )


def window_dump(name: str) -> str:
    text = adb("shell", "dumpsys", "window", "windows", check=False).stdout
    save(name, text)
    return text


def orb_visible(windows: str) -> bool:
    return "package=com.vayu.agent appop=SYSTEM_ALERT_WINDOW" in windows and "(147x147)" in windows


def case_protected() -> None:
    adb("root", check=False)
    time.sleep(0.4)
    adb("shell", "appops", "set", PKG, "SYSTEM_ALERT_WINDOW", "allow", check=False)
    start = adb(
        "shell",
        "am",
        "startservice",
        "-n",
        f"{PKG}/.service.VayuFloatingOrbService",
        "-a",
        "com.vayu.agent.action.SHOW_ORB",
        check=False,
    )
    save("overlay-start.txt", (start.stdout or "") + (start.stderr or ""))
    time.sleep(1.0)
    adb("shell", "input", "keyevent", "3", check=False)  # HOME
    time.sleep(1.0)
    screenshot("protected-home.png")
    home_w = window_dump("protected-windows-home.txt")

    # Permission controller is a protected prompt package.
    adb(
        "shell",
        "am",
        "start",
        "-a",
        "android.intent.action.MANAGE_PERMISSIONS",
        check=False,
    )
    time.sleep(1.2)
    screenshot("protected-permissions.png")
    perm_w = window_dump("protected-windows-permissions.txt")
    perm_focus = adb("shell", "dumpsys", "window", check=False).stdout
    save("protected-focus-permissions.txt", "\n".join([ln for ln in perm_focus.splitlines() if "mCurrentFocus" in ln or "mFocusedApp" in ln][:8]))

    # Chrome camera permission prompt if Chrome is present.
    chrome = "com.android.chrome" in adb("shell", "pm", "list", "packages", check=False).stdout
    chrome_prompt = False
    chrome_w = ""
    if chrome:
        adb("shell", "pm", "revoke", "com.android.chrome", "android.permission.CAMERA", check=False)
        adb("shell", "am", "start", "-a", "android.media.action.IMAGE_CAPTURE", check=False)
        time.sleep(1.4)
        screenshot("protected-camera-prompt.png")
        chrome_w = window_dump("protected-windows-camera.txt")
        chrome_blob = blob(dump_ui("protected-camera.xml"))
        save("protected-camera-blob.txt", chrome_blob)
        chrome_prompt = "Allow" in chrome_blob or "permission" in chrome_blob.lower() or "Camera" in chrome_blob
        adb("shell", "input", "keyevent", "4", check=False)

    adb("shell", "am", "start", "-a", "android.settings.SETTINGS", check=False)
    time.sleep(1.0)
    screenshot("protected-settings.png")
    settings_w = window_dump("protected-windows-settings.txt")

    adb("shell", "input", "keyevent", "26", check=False)  # sleep
    time.sleep(1.0)
    screenshot("protected-lock.png")
    lock_w = window_dump("protected-windows-lock.txt")
    adb("shell", "input", "keyevent", "26", check=False)  # wake
    time.sleep(0.6)
    adb("shell", "input", "swipe", "540", "1800", "540", "400", "300", check=False)
    time.sleep(0.6)

    stop_orb()
    launch_app()
    record(
        "protected",
        {
            "start_stdout": (start.stdout or "").strip(),
            "home_orb_window": orb_visible(home_w),
            "permissions_orb_window": orb_visible(perm_w),
            "settings_orb_window": orb_visible(settings_w),
            "lock_orb_window": orb_visible(lock_w),
            "chrome_present": chrome,
            "chrome_prompt_seen": chrome_prompt,
            "camera_orb_window": orb_visible(chrome_w) if chrome_w else None,
        },
    )


def case_arm64_maps() -> None:
    launch_app()
    time.sleep(0.8)
    pid = adb("shell", "pidof", PKG, check=False).stdout.strip().split()[0]
    maps = adb("shell", "cat", f"/proc/{pid}/maps", check=False).stdout
    save("current-maps.txt", maps)
    abi = adb("shell", "dumpsys", "package", PKG, check=False).stdout
    primary = ""
    for line in abi.splitlines():
        if "primaryCpuAbi=" in line:
            primary = line.strip()
            break
    libs = adb("shell", "run-as", PKG, "ls", "lib", check=False)
    save("run-as-lib.txt", (libs.stdout or "") + (libs.stderr or ""))
    record(
        "arm64_maps_current",
        {
            "pid": pid,
            "primaryCpuAbi_line": primary,
            "maps_graphics_path": "graphics.path" in maps,
            "maps_arm64_linker": "/system/bin/arm64/linker64" in maps,
            "maps_ndk_translation": "libndk_translation.so" in maps,
            "run_as_lib": (libs.stdout or "").strip(),
        },
    )


def case_revoke() -> None:
    token = refresh_owner_session()
    status, devices = engine("GET", "/devices", token)
    save("devices-before-revoke.json", json.dumps(devices, indent=2) if not isinstance(devices, dict) or "detail" not in devices else json.dumps({"http": status, "detail": devices.get("detail")}))
    android_ids = []
    if isinstance(devices, list):
        android_ids = [d.get("device_id") for d in devices if d.get("platform") == "android" and not d.get("revoked")]
    revoked = []
    for did in android_ids:
        st, body = engine("DELETE", f"/devices/{did}", token)
        revoked.append({"device_id": did, "http": st, "revoked_flag": isinstance(body, dict) and body.get("revoked")})
    st_after, devices_after = engine("GET", "/devices", token)
    if isinstance(devices_after, list):
        save(
            "devices-after-revoke.json",
            json.dumps(
                [
                    {
                        "device_id": d.get("device_id"),
                        "platform": d.get("platform"),
                        "revoked": d.get("revoked"),
                    }
                    for d in devices_after
                ],
                indent=2,
            ),
        )
    launch_app()
    nodes = dump_ui("revoke-home.xml")
    screenshot("revoke-home.png")
    # Try a typed command after revoke.
    tap_match(nodes, text="List events")
    time.sleep(0.3)
    hide_ime()
    nodes = dump_ui("revoke-filled.xml")
    tap_match(nodes, desc="Send command")
    time.sleep(2.0)
    after = dump_ui("revoke-after-command.xml")
    screenshot("revoke-after-command.png")
    after_blob = blob(after)
    record(
        "revoke",
        {
            "list_http": status,
            "android_active_before": len(android_ids),
            "revoked": revoked,
            "list_after_http": st_after,
            "android_active_after": (
                sum(1 for d in devices_after if d.get("platform") == "android" and not d.get("revoked"))
                if isinstance(devices_after, list)
                else None
            ),
            "after_blob": after_blob[:1500],
            "shows_unpaired_or_session": any(
                s in after_blob.lower()
                for s in ("pair", "session", "signed out", "unpaired", "revok", "reconnect")
            ),
        },
    )


def case_repair() -> None:
    token = (SECRETS / "owner.session").read_text().strip()
    st, challenge = engine("POST", "/pairing/challenge", token, {"ttl_seconds": 180})
    # Do not persist or print the challenge code.
    code_present = isinstance(challenge, dict) and bool(challenge.get("code") or challenge.get("challenge"))
    st_link, link_body = engine("GET", "/pairing/link", token)
    link = ""
    if isinstance(link_body, dict):
        link = link_body.get("link") or link_body.get("url") or link_body.get("pairing_link") or ""
    if not link and (ENGINE / "pairing.link").exists():
        # pairing.link is a static bootstrap link and may be consumed; prefer challenge if present.
        link = (ENGINE / "pairing.link").read_text().strip()
    launched = False
    if link:
        # Quote the URI for the device shell. Do not write the URI into evidence.
        quoted = "'" + link.replace("'", "") + "'"
        adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", quoted, check=False)
        launched = True
        time.sleep(2.0)
        nodes = dump_ui("repair-prompt.xml")
        screenshot("repair-prompt.png")
        for label in ("Confirm", "Pair", "Continue", "Allow"):
            if tap_match(nodes, text=label):
                time.sleep(1.2)
                break
    launch_app()
    final = dump_ui("repair-final.xml")
    screenshot("repair-final.png")
    record(
        "repair",
        {
            "challenge_http": st,
            "challenge_code_present": code_present,
            "link_http": st_link,
            "view_launched": launched,
            "final_blob": blob(final)[:1200],
            "paired_ui": "Sandbox Armed" in blob(final) or "Tell Vayu what to handle" in blob(final),
        },
    )


def main() -> None:
    LOG.mkdir(parents=True, exist_ok=True)
    steps = [
        ("prep", case_prep),
        ("listening", case_listening),
        ("miduse", case_miduse),
        ("task_stop", case_task_stop),
        ("talkback", case_talkback),
        ("protected", case_protected),
        ("arm64_maps", case_arm64_maps),
        ("revoke", case_revoke),
        ("repair", case_repair),
    ]
    for name, fn in steps:
        print(f"RUN {name}", flush=True)
        try:
            fn()
            print(f"OK {name}", flush=True)
        except Exception as exc:
            record(name + "_error", {"error": type(exc).__name__, "detail": str(exc)[:300]})
            print(f"ERR {name} {type(exc).__name__}", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
