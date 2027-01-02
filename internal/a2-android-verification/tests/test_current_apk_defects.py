#!/usr/bin/env python3
"""Regression checks for the current debug APK on vayu_api35.

These tests encode the defect observations from the nested emulator run.
A corrected APK should pass them. The APK under test is expected to fail
until A1/A2 ship a layout and listening-notice fix.

Does not edit product sources. Does not print secrets.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ADB = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
PKG = "com.vayu.agent"
OUT = Path(__file__).resolve().parents[1] / "evidence" / "followup-20270102T1426Z" / "regression"
MIC_BANNER = "Enable microphone access in Safety to dictate. You can still type a command."
OVERLAY_CONTROLS = ("Grant overlay access", "Show orb", "Hide orb", "Stop orb", "Display and orb")


def adb(*args: str, timeout: int = 30) -> subprocess.CompletedProcess:
    return subprocess.run([ADB, *args], capture_output=True, text=True, timeout=timeout)


def dump_nodes() -> list[dict]:
    OUT.mkdir(parents=True, exist_ok=True)
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml", timeout=20)
    dest = OUT / "ui.xml"
    subprocess.run([ADB, "pull", "/sdcard/ui.xml", str(dest)], capture_output=True, timeout=20)
    if not dest.exists():
        return []
    try:
        root = ET.parse(dest).getroot()
    except ET.ParseError:
        return []
    return [dict(n.attrib) for n in root.iter("node")]


def blob(nodes: list[dict]) -> str:
    parts = []
    for n in nodes:
        if n.get("text"):
            parts.append(n["text"])
        if n.get("content-desc"):
            parts.append(n["content-desc"])
    return "\n".join(parts)


def tap_text(nodes: list[dict], text: str) -> bool:
    for n in nodes:
        if n.get("text") == text and n.get("bounds"):
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", n["bounds"]))
            adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
            return True
    return False


def tap_desc(nodes: list[dict], desc: str) -> bool:
    for n in nodes:
        if n.get("content-desc") == desc and n.get("bounds"):
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", n["bounds"]))
            adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
            return True
    return False


def launch() -> None:
    adb("shell", "am", "start", "-W", "-n", f"{PKG}/.MainActivity")
    time.sleep(1.0)


def open_safety() -> list[dict]:
    adb("shell", "settings", "put", "system", "font_scale", "1.0")
    launch()
    nodes = dump_nodes()
    if not tap_text(nodes, "Safety"):
        adb("shell", "input", "tap", "972", "2270")
    time.sleep(1.0)
    nodes = dump_nodes()
    if "Microphone & Voice" not in blob(nodes) and "Security & Permissions" not in blob(nodes):
        adb("shell", "input", "tap", "972", "2270")
        time.sleep(1.0)
        nodes = dump_nodes()
    for _ in range(4):
        adb("shell", "input", "swipe", "540", "1800", "540", "700", "350")
        time.sleep(0.4)
    return dump_nodes()


def set_mic_toggle(enable: bool) -> None:
    nodes = open_safety()
    mic_bounds = None
    for n in nodes:
        if n.get("text") == "Microphone & Voice":
            mic_bounds = n.get("bounds")
            break
    if not mic_bounds:
        raise AssertionError("Microphone & Voice row missing on Safety")
    _, y1, _, y2 = map(int, re.findall(r"\d+", mic_bounds))
    mid_y = (y1 + y2) // 2
    target = None
    for n in nodes:
        if n.get("checkable") == "true" and n.get("bounds"):
            _x1, cy1, _x2, cy2 = map(int, re.findall(r"\d+", n["bounds"]))
            if abs(((cy1 + cy2) // 2) - mid_y) < 90:
                target = n
                break
    if target is None:
        raise AssertionError("Microphone switch missing on Safety")
    want = "true" if enable else "false"
    if target.get("checked") != want:
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", target["bounds"]))
        adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
        time.sleep(0.7)


class CurrentApkDefectRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        OUT.mkdir(parents=True, exist_ok=True)
        boot = adb("shell", "getprop", "sys.boot_completed").stdout.strip()
        if boot != "1":
            raise unittest.SkipTest("emulator not booted")
        adb("shell", "settings", "put", "system", "font_scale", "1.0")
        adb("shell", "settings", "delete", "secure", "enabled_accessibility_services")
        adb("shell", "settings", "put", "secure", "accessibility_enabled", "0")
        launch()

    @classmethod
    def tearDownClass(cls) -> None:
        adb("shell", "settings", "put", "system", "font_scale", "1.0")
        adb("shell", "cmd", "statusbar", "collapse")

    def test_safety_overlay_controls_reachable(self) -> None:
        nodes = open_safety()
        text = blob(nodes)
        (OUT / "safety-after-scroll.txt").write_text(text)
        missing = [label for label in OVERLAY_CONTROLS if label not in text]
        self.assertEqual(
            missing,
            [],
            "Safety overlay controls must be reachable after scroll/search: " + ", ".join(missing),
        )

    def test_large_text_sandbox_and_calendar_not_clipped(self) -> None:
        adb("shell", "settings", "put", "system", "font_scale", "1.3")
        time.sleep(0.8)
        launch()
        nodes = dump_nodes()
        if not tap_text(nodes, "Vayu"):
            adb("shell", "input", "tap", "108", "2270")
        time.sleep(0.8)
        nodes = dump_nodes()
        text = blob(nodes)
        (OUT / "font-130.txt").write_text(text)
        sandbox = next((n for n in nodes if n.get("text") == "Sandbox Armed"), None)
        self.assertIsNotNone(sandbox, "Sandbox Armed missing at 130 percent text")
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", sandbox["bounds"]))
        width, height = x2 - x1, y2 - y1
        (OUT / "font-130-sandbox-bounds.json").write_text(
            json.dumps({"bounds": sandbox["bounds"], "width": width, "height": height})
        )
        self.assertGreater(
            width,
            height,
            f"Sandbox Armed is clipped/stacked at 130 percent: {sandbox['bounds']}",
        )
        calendar = next((n for n in nodes if n.get("text") == "Open calendar"), None)
        self.assertIsNotNone(calendar, "Open calendar is clipped off the 130 percent home dump")
        cx1, cy1, cx2, cy2 = map(int, re.findall(r"\d+", calendar["bounds"]))
        self.assertGreater(cx2 - cx1, 40, "Open calendar width is clipped")
        self.assertIn("Open calendar", text)
        adb("shell", "settings", "put", "system", "font_scale", "1.0")

    def test_listening_notification_includes_stop(self) -> None:
        adb("shell", "settings", "put", "system", "font_scale", "1.0")
        adb("shell", "pm", "grant", PKG, "android.permission.RECORD_AUDIO")
        set_mic_toggle(True)
        nodes = dump_nodes()
        if not tap_text(nodes, "Vayu"):
            adb("shell", "input", "tap", "108", "2270")
        time.sleep(0.6)
        nodes = dump_nodes()
        tapped = tap_desc(nodes, "Speak to Vayu") or tap_desc(nodes, "Voice command button")
        self.assertTrue(tapped, "Speak control missing")
        time.sleep(0.6)
        adb("shell", "cmd", "statusbar", "expand-notifications")
        time.sleep(0.8)
        shade = blob(dump_nodes())
        (OUT / "listening-shade.txt").write_text(shade)
        adb("shell", "cmd", "statusbar", "collapse")
        # Stop listening if it started.
        nodes = dump_nodes()
        tap_desc(nodes, "Speak to Vayu")
        self.assertIn("Vayu", shade, "Listening notification shade had no Vayu notice")
        self.assertRegex(shade, r"\bStop\b", "Listening notification did not include Stop")

    def test_mic_off_banner_appears_once(self) -> None:
        adb("shell", "settings", "put", "system", "font_scale", "1.0")
        set_mic_toggle(False)
        nodes = dump_nodes()
        if not tap_text(nodes, "Vayu"):
            adb("shell", "input", "tap", "108", "2270")
        time.sleep(0.8)
        nodes = dump_nodes()
        if not tap_desc(nodes, "Speak to Vayu"):
            tap_desc(nodes, "Voice command button")
        time.sleep(0.8)
        nodes = dump_nodes()
        text = blob(nodes)
        (OUT / "mic-off-banner.txt").write_text(text)
        count = text.count(MIC_BANNER)
        (OUT / "mic-off-banner-count.json").write_text(json.dumps({"count": count}))
        self.assertEqual(count, 1, f"mic-off banner appeared {count} times")


if __name__ == "__main__":
    unittest.main(verbosity=2)
