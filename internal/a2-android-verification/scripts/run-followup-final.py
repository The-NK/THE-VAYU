#!/usr/bin/env python3
"""Final follow-up checks. Does not print secrets. Does not mark rows verified."""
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
SHOT = EV / "screenshots" / "final"
UI = EV / "ui" / "final"
LOG = EV / "cases" / "final"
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


def screenshot(name: str) -> None:
    SHOT.mkdir(parents=True, exist_ok=True)
    (SHOT / name).write_bytes(adb_bytes("exec-out", "screencap", "-p"))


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
    (LOG / "final-obs.json").write_text(json.dumps(OBS, indent=2) + "\n")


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


def owner_token() -> str:
    path = SECRETS / "owner.session"
    if path.exists():
        token = path.read_text().strip()
        st, _ = engine("GET", "/session/me", token)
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
    SECRETS.mkdir(parents=True, exist_ok=True)
    path.write_text(token)
    os.chmod(path, 0o600)
    return token


def overlay_state(windows: str) -> dict:
    # Find the Vayu 147x147 overlay block and its visibility flags.
    idx = windows.find("package=com.vayu.agent appop=SYSTEM_ALERT_WINDOW")
    if idx < 0:
        return {"present": False}
    block = windows[idx : idx + 1800]
    return {
        "present": True,
        "size_147": "(147x147)" in block,
        "isVisible_true": "isVisible=true" in block,
        "isOnScreen_true": "isOnScreen=true" in block,
        "mViewVisibility_visible": "mViewVisibility=0x0" in block,
    }


def case_libs() -> None:
    pkg = adb("shell", "dumpsys", "package", PKG, check=False).stdout
    libdir = ""
    abi = ""
    for line in pkg.splitlines():
        if "legacyNativeLibraryDir=" in line:
            libdir = line.split("=", 1)[1].strip()
        if "primaryCpuAbi=" in line:
            abi = line.strip()
    listing = adb("shell", "ls", "-l", libdir + "/x86_64", check=False)
    save("native-lib-x86_64.txt", listing.stdout + listing.stderr)
    pid = adb("shell", "pidof", PKG, check=False).stdout.strip().split()[:1]
    maps = ""
    if pid:
        maps = adb("shell", "cat", f"/proc/{pid[0]}/maps", check=False).stdout
        save("idle-maps-graphics.txt", "\n".join([ln for ln in maps.splitlines() if "graphics.path" in ln or "libandroidx" in ln]) or "NO_MATCH")
    record(
        "libs",
        {
            "primaryCpuAbi_line": abi,
            "libdir_present": bool(libdir),
            "x86_64_listing": listing.stdout.strip(),
            "graphics_path_mapped": "graphics.path" in maps,
        },
    )


def case_repair(record_key: str = "repair") -> None:
    token = owner_token()
    st, challenge = engine("POST", "/pairing/challenge", token, {"ttl_seconds": 180})
    st_link, link_body = engine("GET", "/pairing/link", token)
    code = challenge.get("code") if isinstance(challenge, dict) else None
    link = link_body.get("link") if isinstance(link_body, dict) else None
    launched = False
    continued = False
    connected = False
    prefix = record_key
    if link and code:
        uri = link + ("&" if "?" in link else "?") + "code=" + code
        quoted = "'" + uri.replace("'", "") + "'"
        start = adb("shell", f"am start -a android.intent.action.VIEW -d {quoted}", check=False)
        save(f"{prefix}-intent.txt", "intent_started\nexit=" + str(start.returncode) + "\n")
        launched = True
        time.sleep(1.6)
        nodes = dump_ui(f"{prefix}-confirm.xml")
        screenshot(f"{prefix}-confirm.png")
        continued = tap_match(nodes, text="Continue")
        time.sleep(1.0)
        nodes = dump_ui(f"{prefix}-code.xml")
        screenshot(f"{prefix}-code.png")
        tap_match(nodes, text="One-time code") or tap_xy(540, 1100)
        adb("shell", "input", "text", code, check=False)
        time.sleep(0.4)
        nodes = dump_ui(f"{prefix}-typed.xml")
        connected = tap_match(nodes, text="Connect")
        time.sleep(2.2)
    launch_app()
    nodes = dump_ui(f"{prefix}-home.xml")
    screenshot(f"{prefix}-home.png")
    home = blob(nodes)
    record(
        record_key,
        {
            "challenge_http": st,
            "link_http": st_link,
            "code_present": bool(code),
            "link_present": bool(link),
            "view_launched": launched,
            "continue_tapped": continued,
            "connect_tapped": connected,
            "home_has_composer": "Tell Vayu what to handle" in home,
            "home_sample": home[:800],
        },
    )


def case_protected_with_bridge() -> None:
    adb("root", check=False)
    time.sleep(0.4)
    # Stand-in enable of VayuAccessibilityBridge; not a user-consent grant.
    adb(
        "shell",
        "settings",
        "put",
        "secure",
        "enabled_accessibility_services",
        "com.vayu.agent/com.vayu.agent.service.VayuAccessibilityBridge",
        check=False,
    )
    adb("shell", "settings", "put", "secure", "accessibility_enabled", "1", check=False)
    time.sleep(1.2)
    dump = adb("shell", "dumpsys", "accessibility", check=False).stdout
    save("bridge-dumpsys.txt", dump[:4000])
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
    time.sleep(1.0)
    adb("shell", "input", "keyevent", "3", check=False)
    time.sleep(1.2)
    screenshot("bridge-home.png")
    home_w = adb("shell", "dumpsys", "window", "windows", check=False).stdout
    save("bridge-windows-home.txt", home_w)

    adb("shell", "am", "start", "-a", "android.intent.action.MANAGE_PERMISSIONS", check=False)
    time.sleep(2.0)
    screenshot("bridge-permissions.png")
    perm_w = adb("shell", "dumpsys", "window", "windows", check=False).stdout
    save("bridge-windows-permissions.txt", perm_w)
    focus = adb("shell", "dumpsys", "window", check=False).stdout
    save(
        "bridge-focus-permissions.txt",
        "\n".join([ln for ln in focus.splitlines() if "mCurrentFocus" in ln or "mFocusedApp" in ln][:6]),
    )

    # LocalSafetyGuard banking package is not installed; record absence.
    pkgs = adb("shell", "pm", "list", "packages", check=False).stdout
    banking = [p for p in pkgs.splitlines() if any(x in p.lower() for x in ("bank", "wallet", "paypal", "authenticator"))]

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
    adb("shell", "settings", "delete", "secure", "enabled_accessibility_services", check=False)
    adb("shell", "settings", "put", "secure", "accessibility_enabled", "0", check=False)
    launch_app()
    record(
        "protected_bridge",
        {
            "bridge_bound": "VayuAccessibilityBridge" in dump or "com.vayu.agent" in dump,
            "start_stdout": (start.stdout or "").strip(),
            "home": overlay_state(home_w),
            "permissions": overlay_state(perm_w),
            "banking_packages": banking,
        },
    )


def talkback_focus_line(dump: str) -> str:
    lines = []
    for ln in dump.splitlines():
        if "Accessibility Focus" in ln or "accessibility focus" in ln.lower() or "Focused Node" in ln:
            lines.append(ln.strip())
    return " | ".join(lines[:6])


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
    tap_xy(200, 400)  # explore tap
    time.sleep(0.6)
    trail = []
    for i in range(10):
        dump = adb("shell", "dumpsys", "accessibility", check=False).stdout
        nodes = dump_ui(f"talkback-{i}.xml")
        focused = None
        for n in nodes:
            if n.get("accessibility-focused") == "true":
                focused = {
                    "text": n.get("text"),
                    "desc": n.get("content-desc"),
                    "class": n.get("class"),
                    "bounds": n.get("bounds"),
                }
                break
        trail.append(
            {
                "i": i,
                "dumpsys_focus": talkback_focus_line(dump),
                "xml_focus": focused,
                "sample": blob(nodes)[:180],
            }
        )
        screenshot(f"talkback-{i}.png")
        adb("shell", "input", "swipe", "200", "1100", "880", "1100", "250", check=False)
        time.sleep(0.8)
    save("talkback-last-dumpsys.txt", adb("shell", "dumpsys", "accessibility", check=False).stdout[-6000:])
    adb("shell", "input", "tap", "972", "2270", check=False)
    time.sleep(1.0)
    safety = dump_ui("talkback-safety.xml")
    screenshot("talkback-safety.png")
    adb("shell", "settings", "delete", "secure", "enabled_accessibility_services", check=False)
    adb("shell", "settings", "put", "secure", "accessibility_enabled", "0", check=False)
    record(
        "talkback",
        {
            "trail": trail,
            "xml_labels": [((t.get("xml_focus") or {}).get("desc") or (t.get("xml_focus") or {}).get("text") or "") for t in trail],
            "safety_has_grant": "Grant overlay" in blob(safety),
            "safety_blob": blob(safety)[:900],
            "accessibility_after": adb("shell", "settings", "get", "secure", "accessibility_enabled", check=False).stdout.strip(),
        },
    )


def case_task_stop() -> None:
    launch_app()
    nodes = dump_ui("stop-pre.xml")
    tap_match(nodes, text="Vayu") or tap_xy(108, 2270)
    time.sleep(0.6)
    nodes = dump_ui("stop-home.xml")
    tap_match(nodes, text="Agent")
    time.sleep(0.3)
    # Reveal List events chip.
    adb("shell", "input", "swipe", "900", "1450", "200", "1450", "300", check=False)
    time.sleep(0.4)
    nodes = dump_ui("stop-chips.xml")
    screenshot("stop-chips.png")
    tapped_chip = tap_match(nodes, text="List events")
    time.sleep(0.3)
    hide_ime()
    nodes = dump_ui("stop-filled.xml")
    screenshot("stop-filled.png")
    sent = tap_match(nodes, desc="Send command")
    frames = []
    stop_tapped = False
    execute_tapped = False
    for i in range(18):
        time.sleep(0.25)
        screenshot(f"stop-frame-{i}.png")
        nodes = dump_ui(f"stop-frame-{i}.xml")
        b = blob(nodes)
        frames.append(
            {
                "i": i,
                "has_stop": bool(re.search(r"(^|\n)Stop(\n|$)", b)),
                "has_cancel": "Cancel" in b,
                "has_applying": "Applying" in b,
                "has_thinking": "Thinking" in b or "Planning" in b,
                "sample": b[:260],
            }
        )
        if not execute_tapped:
            for label in ("Execute", "Confirm", "Apply", "Run", "Continue"):
                if label in b and tap_match(nodes, text=label):
                    execute_tapped = True
                    break
        if tap_match(nodes, text="Stop"):
            stop_tapped = True
            screenshot("stop-tapped.png")
            time.sleep(0.8)
            break
        if "FAILED" in b or "COMPLETED" in b or "Done" in b:
            # keep a couple frames then stop looping if already finished
            if i >= 3:
                break
    final = dump_ui("stop-final.xml")
    screenshot("stop-final.png")
    record(
        "task_stop",
        {
            "chip_tapped": tapped_chip,
            "send_tapped": sent,
            "execute_tapped": execute_tapped,
            "stop_tapped": stop_tapped,
            "frames": frames,
            "final_blob": blob(final)[:1200],
        },
    )


def case_miduse() -> None:
    launch_app()
    nodes = dump_ui("miduse-pre.xml")
    tap_match(nodes, text="Vayu") or tap_xy(108, 2270)
    time.sleep(0.5)
    nodes = dump_ui("miduse-home.xml")
    tap_match(nodes, desc="Speak to Vayu") or tap_match(nodes, desc="Voice command button")
    time.sleep(0.45)
    screenshot("miduse-listening.png")
    nodes = dump_ui("miduse-listening.xml")
    before = blob(nodes)
    pid_before = adb("shell", "pidof", PKG, check=False).stdout.strip()
    adb("shell", "appops", "set", PKG, "RECORD_AUDIO", "ignore", check=False)
    time.sleep(0.7)
    screenshot("miduse-after-ignore.png")
    after_nodes = dump_ui("miduse-after.xml")
    pid_after = adb("shell", "pidof", PKG, check=False).stdout.strip()
    adb("shell", "appops", "set", PKG, "RECORD_AUDIO", "allow", check=False)
    adb("shell", "pm", "grant", PKG, "android.permission.RECORD_AUDIO", check=False)
    record(
        "miduse",
        {
            "listening_before": "Listening quietly" in before,
            "pid_before": pid_before,
            "pid_after": pid_after,
            "process_alive": bool(pid_after),
            "before_sample": before[:500],
            "after_blob": blob(after_nodes)[:1000],
            "still_listening": "Listening quietly" in blob(after_nodes),
        },
    )


def case_revoke_ui() -> None:
    token = owner_token()
    st, devices = engine("GET", "/devices", token)
    android_ids = []
    if isinstance(devices, list):
        android_ids = [d.get("device_id") for d in devices if d.get("platform") == "android" and not d.get("revoked")]
    revoked = []
    for did in android_ids:
        rst, body = engine("DELETE", f"/devices/{did}", token)
        revoked.append({"device_id": did, "http": rst, "revoked_flag": isinstance(body, dict) and bool(body.get("revoked"))})
    launch_app()
    nodes = dump_ui("revoke-home.xml")
    screenshot("revoke-home.png")
    tap_match(nodes, text="Vayu") or tap_xy(108, 2270)
    time.sleep(0.6)
    # swipe chips and send List events
    adb("shell", "input", "swipe", "900", "1450", "200", "1450", "300", check=False)
    time.sleep(0.3)
    nodes = dump_ui("revoke-chips.xml")
    tap_match(nodes, text="List events")
    time.sleep(0.3)
    hide_ime()
    nodes = dump_ui("revoke-filled.xml")
    tap_match(nodes, desc="Send command")
    time.sleep(2.2)
    after = dump_ui("revoke-after.xml")
    screenshot("revoke-after.png")
    after_blob = blob(after)
    record(
        "revoke_ui",
        {
            "list_http": st,
            "android_active_before": len(android_ids),
            "revoked": revoked,
            "home_sample": blob(nodes)[:500],
            "after_blob": after_blob[:1200],
            "shows_session_or_pair": any(
                s in after_blob.lower()
                for s in ("pair", "session", "signed", "unpaired", "revok", "reconnect", "unverified", "connect")
            ),
        },
    )


def main() -> None:
    LOG.mkdir(parents=True, exist_ok=True)
    steps = [
        ("libs", case_libs),
        ("repair", case_repair),
        ("protected_bridge", case_protected_with_bridge),
        ("talkback", case_talkback),
        ("task_stop", case_task_stop),
        ("miduse", case_miduse),
        ("revoke_ui", case_revoke_ui),
        ("repair_after_revoke", lambda: case_repair("repair_after_revoke")),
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
