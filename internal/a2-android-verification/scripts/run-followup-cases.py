#!/usr/bin/env python3
"""Follow-up emulator checks. Does not print secrets. Does not mark rows verified."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

REPO = Path("/agent/repos/THE-VAYU")
EV = REPO / "internal/a2-android-verification/evidence/followup-20270102T1426Z"
SHOT = EV / "screenshots"
UI = EV / "ui"
LOG = EV / "cases"
ADB = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
AAPT = os.path.expanduser("~/Android/Sdk/build-tools/35.0.0/aapt")
APKSIGNER = os.path.expanduser("~/Android/Sdk/build-tools/35.0.0/apksigner")
ZIPALIGN = os.path.expanduser("~/Android/Sdk/build-tools/35.0.0/zipalign")
APK = REPO / "android/app/build/outputs/apk/debug/app-debug.apk"
PKG = "com.vayu.agent"
ENGINE = Path("/tmp/vayu-a2-engine")
OBS: dict = {}


def adb(*args: str, check: bool = True, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run([ADB, *args], check=check, capture_output=True, text=True, timeout=timeout)


def adb_bytes(*args: str, timeout: int = 60) -> bytes:
    return subprocess.run([ADB, *args], check=True, capture_output=True, timeout=timeout).stdout


def save(name: str, text: str) -> None:
    path = LOG / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def screenshot(name: str) -> str:
    SHOT.mkdir(parents=True, exist_ok=True)
    path = SHOT / name
    path.write_bytes(adb_bytes("exec-out", "screencap", "-p"))
    return str(path.relative_to(EV))


def dump_ui(name: str) -> tuple[Path, list[dict]]:
    UI.mkdir(parents=True, exist_ok=True)
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml", check=False)
    dest = UI / name
    pull = adb("pull", "/sdcard/ui.xml", str(dest), check=False)
    if pull.returncode != 0 or not dest.exists():
        dest.write_text("<hierarchy/>")
    try:
        root = ET.parse(dest).getroot()
    except ET.ParseError:
        dest.write_text("<hierarchy/>")
        root = ET.parse(dest).getroot()
    nodes = [dict(n.attrib) for n in root.iter("node")]
    texts = []
    for n in nodes:
        t = n.get("text") or ""
        d = n.get("content-desc") or ""
        if t or d:
            texts.append(
                {
                    "text": t,
                    "desc": d,
                    "bounds": n.get("bounds"),
                    "class": n.get("class"),
                    "clickable": n.get("clickable"),
                    "focused": n.get("focused"),
                    "checkable": n.get("checkable"),
                    "checked": n.get("checked"),
                    "scrollable": n.get("scrollable"),
                }
            )
    (UI / name.replace(".xml", ".texts.json")).write_text(json.dumps(texts, indent=2))
    return dest, nodes


def bounds_center(bounds: str) -> tuple[int, int]:
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", bounds))
    return (x1 + x2) // 2, (y1 + y2) // 2


def tap_xy(x: int, y: int) -> None:
    adb("shell", "input", "tap", str(x), str(y))


def tap_match(nodes: list[dict], *, text: str | None = None, desc: str | None = None) -> bool:
    for n in nodes:
        if text is not None and n.get("text") != text:
            continue
        if desc is not None and n.get("content-desc") != desc:
            continue
        if text is None and desc is None:
            continue
        if n.get("bounds"):
            x, y = bounds_center(n["bounds"])
            tap_xy(x, y)
            return True
    return False


def blob(nodes: list[dict]) -> str:
    parts = []
    for n in nodes:
        if n.get("text"):
            parts.append(n["text"])
        if n.get("content-desc"):
            parts.append(n["content-desc"])
    return "\n".join(parts)


def hide_ime() -> None:
    adb("shell", "input", "keyevent", "111", check=False)  # ESCAPE
    time.sleep(0.3)


def launch_app() -> None:
    adb("shell", "am", "start", "-W", "-n", f"{PKG}/.MainActivity", check=False)
    time.sleep(1.2)


def open_tab(name: str) -> list[dict]:
    hide_ime()
    _, nodes = dump_ui(f"before-tab-{name}.xml")
    if not tap_match(nodes, text=name) and not tap_match(nodes, desc=name):
        # bottom nav fallbacks
        coords = {"Vayu": (108, 2270), "Audit": (324, 2270), "Memory": (540, 2270), "Routines": (756, 2270), "Safety": (972, 2270)}
        if name in coords:
            tap_xy(*coords[name])
    time.sleep(1.0)
    _, nodes = dump_ui(f"tab-{name}.xml")
    screenshot(f"tab-{name}.png")
    return nodes


def engine_request(method: str, path: str, body: dict | None = None):
    token = (ENGINE / "owner.token").read_text().strip()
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
            parsed = {"raw": raw[:200]}
        return e.code, parsed


def record(key: str, value) -> None:
    OBS[key] = value
    (LOG / "followup-obs.json").write_text(json.dumps(OBS, indent=2) + "\n")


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
                x1, cy1, x2, cy2 = map(int, re.findall(r"\d+", n["bounds"]))
                if cy1 <= mid_y <= cy2 or abs(((cy1 + cy2) // 2) - mid_y) < 80:
                    target = n
                    break
    before = target.get("checked") if target else None
    want = "true" if enable else "false"
    if target and before != want:
        x, y = bounds_center(target["bounds"])
        tap_xy(x, y)
        time.sleep(0.8)
    _, nodes = dump_ui("safety-mic-after.xml")
    screenshot("safety-mic-after.png")
    after = None
    for n in nodes:
        if n.get("checkable") == "true" and n.get("bounds") and target and n.get("bounds") == target.get("bounds"):
            after = n.get("checked")
    return {"before": before, "after": after, "wanted": want, "blob": blob(nodes)[:800]}


def case_host() -> None:
    lines = []
    lines.append(adb("shell", "getprop", "sys.boot_completed").stdout.strip())
    record(
        "host",
        {
            "boot_completed": adb("shell", "getprop", "sys.boot_completed").stdout.strip(),
            "release": adb("shell", "getprop", "ro.build.version.release").stdout.strip(),
            "abi": adb("shell", "getprop", "ro.product.cpu.abi").stdout.strip(),
            "abilist": adb("shell", "getprop", "ro.product.cpu.abilist").stdout.strip(),
            "native_bridge": adb("shell", "getprop", "ro.dalvik.vm.native.bridge").stdout.strip(),
            "apk_sha256": subprocess.check_output(["sha256sum", str(APK)], text=True).split()[0],
        },
    )


def case_safety_reachability() -> None:
    launch_app()
    nodes = open_tab("Safety")
    searches = []
    for needle in (
        "Display and orb",
        "Grant overlay access",
        "Show orb",
        "Hide orb",
        "Stop orb",
        "Dark theme",
        "English",
    ):
        hit = needle.lower() in blob(nodes).lower()
        searches.append({"needle": needle, "found_before_scroll": hit})
    scrollables = [n for n in nodes if n.get("scrollable") == "true"]
    save(
        "safety-scrollables.txt",
        json.dumps(
            [{"class": n.get("class"), "bounds": n.get("bounds"), "scrollable": n.get("scrollable")} for n in scrollables],
            indent=2,
        ),
    )
    # Try uiautomator-equivalent scroll: swipe the permission list and the outer column.
    for i, (x1, y1, x2, y2) in enumerate(
        (
            (540, 1800, 540, 800),
            (540, 1900, 540, 700),
            (540, 1600, 540, 900),
            (200, 1800, 200, 900),
        )
    ):
        adb("shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), "400")
        time.sleep(0.6)
        _, nodes = dump_ui(f"safety-scroll-{i}.xml")
        screenshot(f"safety-scroll-{i}.png")
        for item in searches:
            if item["needle"].lower() in blob(nodes).lower():
                item["found_after_scroll"] = True
        searches = [
            {**item, "found_after_scroll": item.get("found_after_scroll", False)}
            for item in searches
        ]
    _, nodes = dump_ui("safety-final.xml")
    screenshot("safety-final.png")
    record(
        "safety",
        {
            "searches": searches,
            "final_has_pc_control": "PC control" in blob(nodes),
            "final_has_display_and_orb": "Display and orb" in blob(nodes),
            "final_has_grant": "Grant overlay" in blob(nodes),
            "final_has_show_orb": "Show orb" in blob(nodes),
            "scrollable_count": len(scrollables),
            "final_blob": blob(nodes),
        },
    )


def case_font_clip() -> None:
    adb("shell", "settings", "put", "system", "font_scale", "1.3")
    time.sleep(0.8)
    launch_app()
    hide_ime()
    nodes = open_tab("Vayu")
    screenshot("font-home.png")
    sandbox = next((n for n in nodes if "Sandbox" in (n.get("text") or "")), None)
    calendar = next((n for n in nodes if "calendar" in ((n.get("text") or "") + (n.get("content-desc") or "")).lower()), None)
    record(
        "font",
        {
            "sandbox": sandbox,
            "calendar": calendar,
            "sandbox_text": None if not sandbox else sandbox.get("text"),
            "calendar_text": None if not calendar else (calendar.get("text") or calendar.get("content-desc")),
            "blob": blob(nodes)[:1000],
        },
    )
    adb("shell", "settings", "put", "system", "font_scale", "1.0")
    time.sleep(0.5)


def ensure_listen_ready() -> dict:
    adb("shell", "pm", "grant", PKG, "android.permission.RECORD_AUDIO", check=False)
    adb("shell", "pm", "grant", PKG, "android.permission.POST_NOTIFICATIONS", check=False)
    mic = toggle_safety_mic(True)
    launch_app()
    open_tab("Vayu")
    return mic


def notification_dump(name: str) -> str:
    out = adb("shell", "dumpsys", "notification", "--noredact", check=False).stdout
    save(name, out)
    return out


def case_listening() -> None:
    mic = ensure_listen_ready()
    _, nodes = dump_ui("pre-listen.xml")
    screenshot("pre-listen.png")
    tap_match(nodes, desc="Speak to Vayu") or tap_match(nodes, desc="Voice command button")
    time.sleep(1.4)
    _, nodes = dump_ui("listening.xml")
    screenshot("listening.png")
    listen_blob = blob(nodes)
    shade = notification_dump("listen-notifications.txt")
    adb("shell", "cmd", "statusbar", "expand-notifications", check=False)
    time.sleep(0.8)
    _, shade_nodes = dump_ui("listen-shade.xml")
    screenshot("listen-shade.png")
    shade_blob = blob(shade_nodes)
    adb("shell", "cmd", "statusbar", "collapse", check=False)
    audio = adb("shell", "dumpsys", "audio", check=False).stdout
    save("listen-audio.txt", audio)
    # Try Stop in shade, else tap voice control.
    stopped_via = None
    if "Stop" in shade_blob and "Vayu" in shade_blob:
        tap_match(shade_nodes, text="Stop")
        stopped_via = "notification"
        time.sleep(0.8)
    else:
        launch_app()
        _, nodes = dump_ui("listening-again.xml")
        tap_match(nodes, desc="Speak to Vayu") or tap_match(nodes, desc="Voice command button")
        stopped_via = "in-app-voice-control"
        time.sleep(1.0)
    _, nodes = dump_ui("after-listen-stop.xml")
    screenshot("after-listen-stop.png")
    audio_after = adb("shell", "dumpsys", "audio", check=False).stdout
    save("after-listen-audio.txt", audio_after)
    record(
        "listening",
        {
            "mic_toggle": mic,
            "listening_seen": "Listening quietly" in listen_blob or "Listening" in listen_blob,
            "listen_blob": listen_blob[:1200],
            "shade_has_vayu_voice_notice": "Vayu" in shade and ("Listening" in shade or "speech" in shade.lower() or "dictat" in shade.lower()),
            "shade_has_stop": "Stop" in shade_blob and "Vayu" in shade_blob,
            "shade_blob": shade_blob[:1200],
            "stopped_via": stopped_via,
            "after_blob": blob(nodes)[:800],
            "idle_after": "Idle" in blob(nodes) or "Speak to Vayu" in blob(nodes),
        },
    )


def case_miduse_interrupt() -> None:
    ensure_listen_ready()
    launch_app()
    _, nodes = dump_ui("miduse-pre.xml")
    tap_match(nodes, desc="Speak to Vayu") or tap_match(nodes, desc="Voice command button")
    time.sleep(1.2)
    _, nodes = dump_ui("miduse-listening.xml")
    screenshot("miduse-listening.png")
    listening = "Listening quietly" in blob(nodes)
    pid_before = adb("shell", "pidof", PKG, check=False).stdout.strip()
    # AppOps ignore keeps the process alive more often than pm revoke.
    appops = adb("shell", "appops", "set", PKG, "RECORD_AUDIO", "ignore", check=False)
    time.sleep(1.2)
    pid_after = adb("shell", "pidof", PKG, check=False).stdout.strip()
    _, nodes = dump_ui("miduse-after-appops.xml")
    screenshot("miduse-after-appops.png")
    after_blob = blob(nodes)
    # Restore
    adb("shell", "appops", "set", PKG, "RECORD_AUDIO", "allow", check=False)
    adb("shell", "pm", "grant", PKG, "android.permission.RECORD_AUDIO", check=False)
    record(
        "miduse",
        {
            "listening_before": listening,
            "pid_before": pid_before,
            "pid_after": pid_after,
            "process_alive": bool(pid_after),
            "after_blob": after_blob[:1000],
            "still_listening": "Listening quietly" in after_blob,
            "appops_stderr": appops.stderr[-300:],
        },
    )


def case_task_stop() -> None:
    launch_app()
    open_tab("Vayu")
    hide_ime()
    _, nodes = dump_ui("stop-pre.xml")
    tap_match(nodes, text="Agent") or tap_match(nodes, desc="Agent")
    time.sleep(0.4)
    # Focus composer and type a longer command.
    _, nodes = dump_ui("stop-agent.xml")
    if not tap_match(nodes, text="Tell Vayu what to handle..."):
        tap_xy(400, 1500)
    time.sleep(0.3)
    adb("shell", "input", "text", "count%sfrom%s1%sto%s30", check=False)
    time.sleep(0.3)
    hide_ime()
    _, nodes = dump_ui("stop-typed.xml")
    screenshot("stop-typed.png")
    tap_match(nodes, desc="Send command") or tap_xy(980, 1500)
    frames = []
    stop_seen = False
    for i in range(12):
        time.sleep(0.25)
        _, nodes = dump_ui(f"stop-frame-{i}.xml")
        b = blob(nodes)
        frames.append(b[:400])
        if re.search(r"\bStop\b", b) and ("Applying" in b or "EXECUTING" in b or "Stop" in b):
            screenshot(f"stop-frame-{i}.png")
            if tap_match(nodes, text="Stop"):
                stop_seen = True
                time.sleep(0.8)
                break
    _, nodes = dump_ui("stop-final.xml")
    screenshot("stop-final.png")
    record(
        "task_stop",
        {
            "stop_tapped": stop_seen,
            "final_blob": blob(nodes)[:1200],
            "frames": frames,
        },
    )


def case_meminfo() -> None:
    launch_app()
    before = adb("shell", "dumpsys", "meminfo", PKG, check=False).stdout
    save("meminfo-before.txt", before)
    trim = adb("shell", "am", "send-trim-memory", PKG, "RUNNING_CRITICAL", check=False)
    time.sleep(1.0)
    after = adb("shell", "dumpsys", "meminfo", PKG, check=False).stdout
    save("meminfo-after-trim.txt", after)
    pid = adb("shell", "pidof", PKG, check=False).stdout.strip()
    _, nodes = dump_ui("after-trim.xml")
    screenshot("after-trim.png")

    def pss(text: str) -> str | None:
        m = re.search(r"TOTAL PSS:\s+(\d+)", text) or re.search(r"TOTAL\s+(\d+)", text)
        return m.group(1) if m else None

    record(
        "meminfo",
        {
            "trim_exit": trim.returncode,
            "pid_after": pid,
            "pss_before_kb": pss(before),
            "pss_after_kb": pss(after),
            "ui_usable": "Tell Vayu what to handle" in blob(nodes) or "VAYU" in blob(nodes),
        },
    )


def focused_node(nodes: list[dict]) -> dict | None:
    for n in nodes:
        if n.get("focused") == "true":
            return {
                "text": n.get("text"),
                "desc": n.get("content-desc"),
                "class": n.get("class"),
                "bounds": n.get("bounds"),
            }
    return None


def case_talkback_nav() -> None:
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
    time.sleep(1.5)
    launch_app()
    open_tab("Vayu")
    trail = []
    for i in range(14):
        _, nodes = dump_ui(f"talkback-swipe-{i}.xml")
        if i == 0:
            screenshot("talkback-home.png")
        trail.append({"i": i, "focused": focused_node(nodes), "sample": blob(nodes)[:300]})
        # TalkBack next: swipe right
        adb("shell", "input", "swipe", "200", "1200", "880", "1200", "180")
        time.sleep(0.55)
    screenshot("talkback-after-swipes.png")
    # Try activate Safety by dump tap after TalkBack exploration
    nodes = open_tab("Safety")
    screenshot("talkback-safety.png")
    safety_blob = blob(nodes)
    # Disable TalkBack without empty-string crash
    adb("shell", "settings", "delete", "secure", "enabled_accessibility_services", check=False)
    adb("shell", "settings", "put", "secure", "accessibility_enabled", "0", check=False)
    time.sleep(0.8)
    record(
        "talkback",
        {
            "trail": trail,
            "focused_labels": [
                (t.get("focused") or {}).get("desc") or (t.get("focused") or {}).get("text")
                for t in trail
            ],
            "safety_has_overlay_controls": any(x in safety_blob for x in ("Show orb", "Grant overlay", "Stop orb")),
            "safety_blob": safety_blob[:1000],
        },
    )


def case_unsupported_install() -> None:
    before = adb("shell", "dumpsys", "package", PKG, check=False).stdout
    save("wq435-before-package.txt", before)
    proc = adb("install", "--abi", "armeabi-v7a", "-r", str(APK), check=False, timeout=90)
    save("wq435-abi-install.txt", f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}\nexit={proc.returncode}\n")
    # Disposable minSdk fixture: unsigned parse of a non-apk is not SDK; craft a tiny invalid SDK via install of truncated apk.
    truncated = EV / "fixtures" / "truncated.apk"
    truncated.parent.mkdir(parents=True, exist_ok=True)
    truncated.write_bytes(APK.read_bytes()[:2048])
    bad = adb("install", str(truncated), check=False, timeout=40)
    save("wq435-truncated-install.txt", f"stdout:\n{bad.stdout}\nstderr:\n{bad.stderr}\nexit={bad.returncode}\n")
    after = adb("shell", "dumpsys", "package", PKG, check=False).stdout
    save("wq435-after-package.txt", after)
    launch_app()
    _, nodes = dump_ui("wq435-after.xml")
    screenshot("wq435-after.png")
    record(
        "wq435",
        {
            "abi_install_exit": proc.returncode,
            "abi_stdout": proc.stdout,
            "abi_stderr": proc.stderr,
            "truncated_exit": bad.returncode,
            "truncated_stdout": bad.stdout,
            "truncated_stderr": bad.stderr,
            "package_still_present": "versionName=0.4.0" in after,
            "ui_blob": blob(nodes)[:600],
        },
    )


def case_interrupted_install() -> None:
    size = APK.stat().st_size
    create = adb("shell", "pm", "install-create", "-r", "-S", str(size), check=False)
    save("wq437-create.txt", create.stdout + create.stderr)
    m = re.search(r"\[(\d+)\]", create.stdout)
    session = m.group(1) if m else None
    wrote = ""
    abandoned = ""
    if session:
        # Write only a prefix, then abandon before commit.
        chunk = APK.read_bytes()[: max(4096, size // 8)]
        tmp = "/data/local/tmp/partial.apk"
        adb("push", str(APK), tmp, check=False)
        write = adb(
            "shell",
            "pm",
            "install-write",
            "-S",
            str(len(chunk)),
            session,
            "base",
            check=False,
        )
        # install-write from stdin is unreliable over adb shell; push then cmd package
        wrote = write.stdout + write.stderr
        abandon = adb("shell", "pm", "install-abandon", session, check=False)
        abandoned = abandon.stdout + abandon.stderr
        save("wq437-write.txt", wrote)
        save("wq437-abandon.txt", abandoned)
    # Also interrupt a streamed adb install.
    proc = subprocess.Popen([ADB, "install", "-r", str(APK)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(0.15)
    proc.kill()
    try:
        out, err = proc.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = "", "timeout"
    save("wq437-killed-adb-install.txt", f"stdout:\n{out}\nstderr:\n{err}\nreturn={proc.returncode}\n")
    time.sleep(1.0)
    pkg = adb("shell", "dumpsys", "package", PKG, check=False).stdout
    save("wq437-after-package.txt", pkg)
    launch_app()
    _, nodes = dump_ui("wq437-after.xml")
    screenshot("wq437-after.png")
    record(
        "wq437",
        {
            "session": session,
            "create": create.stdout.strip(),
            "abandoned": abandoned.strip(),
            "killed_install_return": proc.returncode,
            "killed_stdout": out,
            "killed_stderr": err,
            "package_present": "versionName=0.4.0" in pkg,
            "ui_blob": blob(nodes)[:600],
        },
    )


def case_arm64_load() -> None:
    info = {
        "abilist": adb("shell", "getprop", "ro.product.cpu.abilist").stdout.strip(),
        "native_bridge": adb("shell", "getprop", "ro.dalvik.vm.native.bridge").stdout.strip(),
        "primaryCpuAbi": None,
    }
    pkg = adb("shell", "dumpsys", "package", PKG, check=False).stdout
    m = re.search(r"primaryCpuAbi=(\S+)", pkg)
    info["primaryCpuAbi"] = m.group(1) if m else None
    libs = subprocess.check_output([AAPT, "list", str(APK)], text=True)
    info["apk_libs"] = [line for line in libs.splitlines() if line.startswith("lib/")]
    # Root is needed for maps; label stand-in.
    adb("root", check=False)
    time.sleep(1.0)
    adb("wait-for-device", check=False)
    launch_app()
    time.sleep(1.0)
    pid = adb("shell", "pidof", PKG, check=False).stdout.strip()
    maps = adb("shell", "cat", f"/proc/{pid}/maps", check=False).stdout if pid else ""
    save("arm64-maps.txt", maps)
    info["maps_x86_64_graphics"] = "lib/x86_64/libandroidx.graphics.path.so" in maps or "libandroidx.graphics.path.so" in maps
    info["maps_arm64"] = "arm64" in maps and "graphics.path" in maps
    info["maps_has_ndk_translation"] = "libndk_translation" in maps
    info["pid"] = pid
    # Build arm64-only fixture and try load.
    fixture_dir = EV / "fixtures"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    raw = fixture_dir / "arm64-only-unsigned.apk"
    aligned = fixture_dir / "arm64-only-aligned.apk"
    signed = fixture_dir / "arm64-only.apk"
    with zipfile.ZipFile(APK, "r") as zin, zipfile.ZipFile(raw, "w") as zout:
        for item in zin.infolist():
            if item.filename.startswith("lib/") and not item.filename.startswith("lib/arm64-v8a/"):
                continue
            if item.filename.startswith("META-INF/"):
                continue
            zout.writestr(item, zin.read(item.filename))
    subprocess.check_call([ZIPALIGN, "-f", "4", str(raw), str(aligned)])
    sign = subprocess.run(
        [
            APKSIGNER,
            "sign",
            "--ks",
            os.path.expanduser("~/.android/debug.keystore"),
            "--ks-pass",
            "pass:android",
            "--key-pass",
            "pass:android",
            "--ks-key-alias",
            "androiddebugkey",
            "--out",
            str(signed),
            str(aligned),
        ],
        capture_output=True,
        text=True,
    )
    save("arm64-sign.txt", sign.stdout + sign.stderr + f"\nexit={sign.returncode}\n")
    inst = adb("install", "-r", str(signed), check=False, timeout=90)
    save("arm64-install.txt", inst.stdout + inst.stderr + f"\nexit={inst.returncode}\n")
    pkg2 = adb("shell", "dumpsys", "package", PKG, check=False).stdout
    m2 = re.search(r"primaryCpuAbi=(\S+)", pkg2)
    info["arm64_fixture_install_exit"] = inst.returncode
    info["arm64_fixture_stdout"] = inst.stdout
    info["arm64_fixture_stderr"] = inst.stderr
    info["primaryCpuAbi_after_fixture"] = m2.group(1) if m2 else None
    launch_app()
    time.sleep(1.5)
    _, nodes = dump_ui("arm64-launch.xml")
    screenshot("arm64-launch.png")
    pid2 = adb("shell", "pidof", PKG, check=False).stdout.strip()
    maps2 = adb("shell", "cat", f"/proc/{pid2}/maps", check=False).stdout if pid2 else ""
    save("arm64-fixture-maps.txt", maps2)
    info["fixture_pid"] = pid2
    info["fixture_maps_arm64_lib"] = "lib/arm64-v8a/libandroidx.graphics.path.so" in maps2 or (
        "graphics.path" in maps2 and "arm64" in maps2
    )
    info["fixture_maps_translation"] = "libndk_translation" in maps2
    info["fixture_ui"] = blob(nodes)[:500]
    # Restore original x86_64 APK
    restore = adb("install", "-r", str(APK), check=False, timeout=90)
    save("arm64-restore-install.txt", restore.stdout + restore.stderr)
    info["restore_exit"] = restore.returncode
    adb("unroot", check=False)
    time.sleep(1.0)
    adb("wait-for-device", check=False)
    record("at299", info)


def overlay_windows() -> str:
    out = adb("shell", "dumpsys", "window", "windows", check=False).stdout
    lines = [ln for ln in out.splitlines() if "com.vayu.agent" in ln or "APPLICATION_OVERLAY" in ln or "mAttrs=" in ln]
    return "\n".join(lines[:80])


def case_protected_overlay() -> None:
    adb("root", check=False)
    time.sleep(1.0)
    adb("wait-for-device", check=False)
    adb("shell", "appops", "set", PKG, "SYSTEM_ALERT_WINDOW", "allow", check=False)
    start = adb(
        "shell",
        "am",
        "start-foreground-service",
        "-n",
        f"{PKG}/.service.VayuFloatingOrbService",
        "-a",
        "com.vayu.agent.action.SHOW_ORB",
        check=False,
    )
    save("overlay-start.txt", start.stdout + start.stderr)
    time.sleep(1.2)
    save("overlay-windows-home.txt", overlay_windows())
    screenshot("overlay-home.png")
    # Permission prompt
    adb("shell", "pm", "revoke", PKG, "android.permission.RECORD_AUDIO", check=False)
    time.sleep(0.8)
    launch_app()
    time.sleep(1.0)
    _, nodes = dump_ui("overlay-after-revoke.xml")
    # App may have been killed by revoke; relaunch and tap speak
    launch_app()
    time.sleep(1.0)
    adb("shell", "pm", "grant", PKG, "android.permission.RECORD_AUDIO", check=False)
    # Force a permission prompt by revoke then speak
    adb("shell", "pm", "revoke", PKG, "android.permission.POST_NOTIFICATIONS", check=False)
    time.sleep(0.5)
    launch_app()
    _, nodes = dump_ui("overlay-perm-prompt.xml")
    screenshot("overlay-perm-prompt.png")
    save("overlay-windows-prompt.txt", overlay_windows())
    prompt_blob = blob(nodes)
    # Settings
    adb("shell", "am", "start", "-a", "android.settings.SETTINGS", check=False)
    time.sleep(1.2)
    screenshot("overlay-settings.png")
    save("overlay-windows-settings.txt", overlay_windows())
    _, settings_nodes = dump_ui("overlay-settings.xml")
    # Permission controller if still showing
    adb("shell", "am", "start", "-a", "android.settings.APPLICATION_DETAILS_SETTINGS", "-d", f"package:{PKG}", check=False)
    time.sleep(1.0)
    screenshot("overlay-app-details.png")
    save("overlay-windows-details.txt", overlay_windows())
    # Lock
    adb("shell", "input", "keyevent", "26", check=False)
    time.sleep(1.0)
    screenshot("overlay-lock.png")
    save("overlay-windows-lock.txt", overlay_windows())
    adb("shell", "input", "keyevent", "26", check=False)
    time.sleep(0.6)
    adb("shell", "input", "swipe", "540", "1800", "540", "400", "300", check=False)
    time.sleep(0.6)
    # Restore notifications
    adb("shell", "pm", "grant", PKG, "android.permission.POST_NOTIFICATIONS", check=False)
    adb("shell", "pm", "grant", PKG, "android.permission.RECORD_AUDIO", check=False)
    record(
        "protected",
        {
            "start_stdout": start.stdout,
            "start_stderr": start.stderr,
            "prompt_blob": prompt_blob[:800],
            "settings_blob": blob(settings_nodes)[:500],
            "home_windows": (LOG / "overlay-windows-home.txt").read_text()[:800],
            "prompt_windows": (LOG / "overlay-windows-prompt.txt").read_text()[:800],
            "lock_windows": (LOG / "overlay-windows-lock.txt").read_text()[:800],
        },
    )


def case_device_revoke() -> None:
    status, devices = engine_request("GET", "/devices")
    android = []
    if isinstance(devices, list):
        android = [d for d in devices if d.get("platform") == "android" and not d.get("revoked")]
    save(
        "devices-before-revoke.json",
        json.dumps(
            [{"device_id": d.get("device_id"), "platform": d.get("platform"), "revoked": d.get("revoked")} for d in (devices if isinstance(devices, list) else [])],
            indent=2,
        ),
    )
    revoked = []
    for d in android:
        code, body = engine_request("DELETE", f"/devices/{d['device_id']}")
        revoked.append({"device_id": d["device_id"], "http": code, "body_revoked": bool(isinstance(body, dict) and body.get("revoked"))})
    launch_app()
    time.sleep(1.0)
    # Trigger a command so the app notices session loss
    open_tab("Vayu")
    _, nodes = dump_ui("revoke-home.xml")
    screenshot("revoke-home.png")
    if tap_match(nodes, text="Tell Vayu what to handle..."):
        time.sleep(0.2)
        adb("shell", "input", "text", "List%sevents", check=False)
        hide_ime()
        _, nodes = dump_ui("revoke-typed.xml")
        tap_match(nodes, desc="Send command")
        time.sleep(2.0)
    _, nodes = dump_ui("revoke-after-command.xml")
    screenshot("revoke-after-command.png")
    record(
        "revoke",
        {
            "list_http": status,
            "android_active_before": len(android),
            "revoked": revoked,
            "after_blob": blob(nodes)[:1200],
            "shows_unpaired_or_session": any(
                s in blob(nodes)
                for s in ("Pair with your PC", "session", "Session", "pair", "unverified", "Interrupted", "Connect")
            ),
        },
    )


def case_repair() -> None:
    # Fresh challenge; never write secrets into evidence.
    code_http, challenge = engine_request("POST", "/pairing/challenge", {"ttl_seconds": 180})
    link_http, link = engine_request("GET", "/pairing/link")
    secret_dir = Path("/tmp/vayu-a2-followup")
    secret_dir.mkdir(parents=True, exist_ok=True)
    if isinstance(challenge, dict) and challenge.get("code"):
        (secret_dir / "challenge.code").write_text(challenge["code"])
        os.chmod(secret_dir / "challenge.code", 0o600)
    pairing_link = link.get("link") if isinstance(link, dict) else None
    if pairing_link and isinstance(challenge, dict) and challenge.get("code"):
        uri = pairing_link + "&code=" + challenge["code"]
        # Quote for the device shell so & survives.
        quoted = "'" + uri.replace("'", "'\\''") + "'"
        start = adb("shell", f"am start -a android.intent.action.VIEW -d {quoted}", check=False)
        save("repair-intent.txt", "intent_started\n" + start.stdout + start.stderr)
        time.sleep(1.5)
        _, nodes = dump_ui("repair-confirm.xml")
        screenshot("repair-confirm.png")
        tap_match(nodes, text="Continue")
        time.sleep(1.0)
        _, nodes = dump_ui("repair-code.xml")
        # Type code without logging it
        tap_match(nodes, text="One-time code") or tap_xy(540, 1100)
        adb("shell", "input", "text", challenge["code"], check=False)
        time.sleep(0.4)
        _, nodes = dump_ui("repair-typed.xml")
        tap_match(nodes, text="Connect")
        time.sleep(2.0)
    _, nodes = dump_ui("repair-final.xml")
    screenshot("repair-final.png")
    record(
        "repair",
        {
            "challenge_http": code_http,
            "link_http": link_http,
            "paired": "Pair with your PC" not in blob(nodes) and "VAYU" in blob(nodes),
            "final_blob": blob(nodes)[:600],
        },
    )


def case_mic_banner() -> None:
    toggle_safety_mic(False)
    launch_app()
    nodes = open_tab("Vayu")
    screenshot("mic-off-home.png")
    text = blob(nodes)
    needle = "Enable microphone access in Safety to dictate. You can still type a command."
    record(
        "mic_banner",
        {
            "count": text.count(needle),
            "blob": text[:800],
        },
    )
    toggle_safety_mic(True)


def main() -> None:
    for p in (EV, SHOT, UI, LOG):
        p.mkdir(parents=True, exist_ok=True)
    (EV / "host-check.txt").write_text(Path("/tmp/vayu-a2-followup/host-check.txt").read_text() if Path("/tmp/vayu-a2-followup/host-check.txt").exists() else "")
    steps = [
        ("host", case_host),
        ("safety", case_safety_reachability),
        ("font", case_font_clip),
        ("listening", case_listening),
        ("miduse", case_miduse_interrupt),
        ("task_stop", case_task_stop),
        ("meminfo", case_meminfo),
        ("talkback", case_talkback_nav),
        ("mic_banner", case_mic_banner),
        ("wq435", case_unsupported_install),
        ("wq437", case_interrupted_install),
        ("at299", case_arm64_load),
        ("protected", case_protected_overlay),
        ("revoke", case_device_revoke),
        ("repair", case_repair),
    ]
    for name, fn in steps:
        print("RUN", name, flush=True)
        try:
            fn()
            print("OK", name, flush=True)
        except Exception as exc:
            record(name + "_error", f"{type(exc).__name__}: {exc}")
            print("ERR", name, type(exc).__name__, exc, flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
