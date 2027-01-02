#!/usr/bin/env python3
"""Apply follow-up emulator notes to the acceptance ledger. Never marks verified."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path("/agent/repos/THE-VAYU/internal/a2-android-verification")
LEDGER = ROOT / "acceptance-ledger.json"
FOLLOW = "internal/a2-android-verification/evidence/followup-20270102T1426Z"
NESTED = "internal/a2-android-verification/evidence/nested-20270102T1325Z"

# Follow-up notes keyed by row id. result may change; verified stays false.
UPDATES: dict[str, dict] = {
    "AT-020": {
        "emulator_evidence": "Follow-up recaptured Listening quietly and in-app Stop returning Idle. Notification shade still had no Vayu voice notice. Mid-listen RECORD_AUDIO appops ignore was retried; uiautomator dumps landed after listening had already ended, so a live interruption banner while the process stayed alive was still not captured. Nested OS revoke still killed the process.",
        "reason": "Listening lifecycle observed on emulator. Live mid-use interruption banner still missing. AT-289 remains physical.",
    },
    "AT-045": {
        "emulator_evidence": "Fresh Safety dumps after four swipes still ended at PC control. Grant/Show/Hide/Stop orb stayed absent. Stand-in SHOW_ORB created a 147x147 APPLICATION_OVERLAY. Expand/collapse of a draft panel was not observed.",
        "reason": "Orb expand/collapse remains blocked by AND-SAFETY-OVERLAY-CLIP-001.",
    },
    "AT-046": {
        "emulator_evidence": "Home still showed the overlay-denied fallback when overlay was denied. Fresh Safety search/scroll did not reveal Grant overlay access.",
        "reason": "Fallback observed. Grant explanation remains unreachable.",
    },
    "AT-047": {
        "emulator_evidence": "Stand-in overlay start and later stop were repeated. In-app overlay revoke controls stayed unreachable.",
        "reason": "Stand-in revoke path only. In-app controls remain clipped.",
    },
    "AT-048": {
        "emulator_evidence": "Without VayuAccessibilityBridge, the stand-in 147x147 overlay stayed visible on permissioncontroller. With a settings-put bridge enable, Permission manager hid the overlay (isVisible=false, screenshot showed no orb). Home still showed the overlay. Lock screenshot was black while dumpsys still listed the overlay window. No banking app was installed.",
        "reason": "Protected-surface hide observed only after stand-in bridge enable. Full protected-app audit remains open. See AND-OVERLAY-BRIDGE-001.",
        "evidence_kind": "stand-in",
    },
    "AT-098": {
        "emulator_evidence": "Same debug APK remained installed. Follow-up listening, Safety, packaging faults, and arm64 fixture launch ran. Unit tests still were not recompiled; AnswerFormatTest.kt was not patched.",
        "reason": "Install and UI ran. Unit-test compile gap remains. Not a physical package result.",
    },
    "AT-159": {
        "emulator_evidence": "TalkBack was enabled (touch exploration on, TalkBack bound). Swipe navigation on Safety and home did not produce accessibility-focused labels in uiautomator dumps or a visible focus ring. Overlay controls stayed undiscoverable. This is not a manual device audit.",
        "reason": "Emulator TalkBack navigation still incomplete. Physical TalkBack audit required.",
    },
    "AT-274": {
        "emulator_evidence": "Font scale 1.3 again stacked Sandbox Armed at bounds [920,188][995,511] and clipped Open calendar. TalkBack plus floating flow stayed unreachable.",
        "reason": "Large-text clip and unreachable floating controls remain.",
    },
    "AT-287": {
        "emulator_evidence": "No 16/44.1/48 kHz fixture run was executed on this follow-up.",
        "reason": "Needs audio fixture comparison. Not closed by emulator UI observation.",
    },
    "AT-288": {
        "emulator_evidence": "No USB microphone was attached to unplug during recognition.",
        "reason": "Hardware microphone change is unavailable on this host.",
    },
    "AT-289": {
        "emulator_evidence": "Emulator RECORD_AUDIO observations remain under AT-020. This row still requires a physical test record.",
        "reason": "Physical phone required. Emulator result is not a physical result.",
    },
    "AT-299": {
        "result": "PARTIAL_EMULATOR",
        "evidence_kind": "emulator",
        "emulator_evidence": "This x86_64 image advertises arm64-v8a and libndk_translation.so. An arm64-only fixture of the same debug APK installed with primaryCpuAbi=arm64-v8a and launched the VAYU UI. Process maps showed /system/bin/arm64/linker64, arm64 libc, and libndk_translation.so. libandroidx.graphics.path.so was not mapped during launch. The original x86_64 APK was restored. No physical arm64 device was used.",
        "reason": "arm64 translated load ran on this emulator. Native graphics.path mapping and a physical arm64 device remain open.",
    },
    "AT-300": {
        "emulator_evidence": "Physical Android recording and rotation were not available.",
        "reason": "Physical phone required.",
    },
    "AT-301": {
        "emulator_evidence": "Follow-up did not repeat force-stop. Nested force-stop relaunch remains the process-kill evidence.",
        "reason": "Emulator process kill and relaunch observed previously. Not an arm64 physical service trace.",
    },
    "AT-308": {
        "emulator_evidence": "No English/Telugu/Hindi corpus comparison was run.",
        "reason": "Needs fixture engines and quality scores.",
    },
    "AT-309": {
        "emulator_evidence": "dumpsys meminfo recorded TOTAL PSS 123501 kB before trim and 122250 kB after RUNNING_CRITICAL. Process stayed alive and the typed UI stayed usable. No on-device transcription pack was loaded.",
        "reason": "Memory profile collected. Pack-load transcription under pressure was not demonstrated.",
    },
    "AT-310": {
        "emulator_evidence": "Follow-up did not repeat the offline typed command. Nested offline List events handling remains the recorded observation.",
        "reason": "Network-disabled typed path observed previously. Local speech-model workflow was not demonstrated.",
    },
    "AT-320": {
        "emulator_evidence": "Overlay denial fallback remained visible on the home screen during follow-up.",
        "reason": "Emulator screenshot evidence only. Not a physical-device result.",
    },
    "AT-321": {
        "emulator_evidence": "Follow-up listening showed Listening quietly. In-app Speak tap returned Idle. Shade still had no Vayu voice notification and no Stop.",
        "reason": "Voice-service notification Stop was not observed. Overlay notification Stop is stand-in only.",
    },
    "AT-322": {
        "emulator_evidence": "Follow-up did not repeat battery saver. Nested battery-saver observation remains.",
        "reason": "No bypass observed previously. User-visible battery limitation text was not observed.",
    },
    "AT-323": {
        "emulator_evidence": "Nested replay rejection remains. Follow-up revoke then re-pair used a fresh challenge and later restored a paired session.",
        "reason": "Android pairing observation recorded. Not marked verified.",
    },
    "AT-326": {
        "emulator_evidence": "Windows NVDA was not run.",
        "reason": "Do not duplicate Windows A2 checks.",
    },
    "AT-327": {
        "emulator_evidence": "TalkBack Safety dump still ended at PC control. Grant/Show/Hide/Stop orb were absent.",
        "reason": "Required overlay Stop was not reachable through the app UI.",
    },
    "AT-328": {
        "emulator_evidence": "Regression test at font scale 1.3 failed: Sandbox Armed width 75 height 323; Open calendar missing from the dump.",
        "reason": "Required header action clipped. See AND-LARGETEXT-SANDBOX-001.",
    },
    "AT-368": {
        "emulator_evidence": "130 percent text still clipped Sandbox Armed and Open calendar. Telugu locale remains absent.",
        "reason": "Android enlarged-text render failed. Telugu locale is absent.",
    },
    "AX-27.3": {
        "emulator_evidence": "Mic-off banner still appeared and typing remained available. Overlay grant UI stayed unreachable. Regression counted the mic-off banner twice.",
        "reason": "Deny paths observed. Overlay grant path incomplete.",
    },
    "EXEC-140": {
        "emulator_evidence": "No JNI bridge. Unit tests were not patched.",
        "reason": "Emulator does not create the missing JNI test.",
    },
    "EXEC-143": {
        "emulator_evidence": "Follow-up reinstalled an arm64 fixture and restored the original APK. No old-pack upgrade fixture was used.",
        "reason": "Same-version reinstall retain observed. Pack integrity migration not tested.",
    },
    "EXEC-154": {
        "emulator_evidence": "Physical CPU/battery telemetry was not collected.",
        "reason": "Physical phone required.",
    },
    "EXEC-169": {
        "emulator_evidence": "Clean CI dependency report was not produced on this verification branch.",
        "reason": "Clean CI dependency report still required.",
    },
    "EXEC-173": {
        "emulator_evidence": "Physical clean install was not performed.",
        "reason": "Physical phone required. Emulator first launch is recorded separately under AT-098.",
    },
    "EXEC-174": {
        "emulator_evidence": "Same-version reinstall during AT-299 restore kept the installed package. Cross-version upgrade was not run.",
        "reason": "Same-version retain observed. Cross-version candidate upgrade not run.",
    },
    "EXEC-178": {
        "emulator_evidence": "Follow-up listening and the regression shade dump showed no Vayu speech notification and no Stop.",
        "reason": "Required accurate speech-service notification was not shown.",
    },
    "EXEC-181": {
        "emulator_evidence": "Follow-up revoke produced Session expired. Pair again. A later pair restored List events COMPLETED.",
        "reason": "Emulator pairing observation. Not a physical-device result.",
    },
    "EXEC-193": {
        "emulator_evidence": "TalkBack swipe trail on this follow-up did not yield labeled accessibility focus. Nested dumps still show core labels. This is not an audio swipe review.",
        "reason": "Labels present in dumps. Manual TalkBack swipe review still required.",
    },
    "EXEC-197": {
        "emulator_evidence": "Speak control stayed labeled. Accidental Listening was not observed in idle dumps.",
        "reason": "No recording started from the dump alone. Manual TalkBack interaction still required.",
    },
    "EXEC-311": {
        "emulator_evidence": "Owner DELETE /devices/{id} revoked four android devices. The next List events command showed Session expired. Pair again. A later pair restored the command UI. No Windows staging client was used.",
        "reason": "Emulator pair and revoke observed. Not marked verified.",
    },
    "EXEC-330": {
        "emulator_evidence": "Windows client was not used.",
        "reason": "Cross-device rows need a Windows client. Windows A2 checks were not duplicated.",
    },
    "EXEC-334": {
        "emulator_evidence": "Follow-up TalkBack dumps and screenshots stored. Not marked verified.",
        "reason": "Evidence status recorded. Not falsely marked verified.",
    },
    "WQ-097": {"reason": "Physical phone required."},
    "WQ-098": {"reason": "Physical phone required."},
    "WQ-099": {"reason": "Physical phone required."},
    "WQ-100": {"reason": "Physical phone required."},
    "WQ-393": {"reason": "Windows client required."},
    "WQ-394": {"reason": "Windows client required."},
    "WQ-395": {"reason": "Windows client required."},
    "WQ-396": {"reason": "Windows client required."},
    "WQ-397": {"reason": "Windows client required."},
    "WQ-398": {"reason": "Windows client required."},
    "WQ-399": {"reason": "Windows client required."},
    "WQ-400": {"reason": "Windows client required."},
    "WQ-401": {
        "emulator_evidence": "Follow-up revoke and re-pair reused the local HTTPS engine. Token-at-rest was not inspected.",
        "reason": "Emulator pairing observation. Token-at-rest inspection was not performed.",
    },
    "WQ-402": {
        "emulator_evidence": "Follow-up pairing dialog showed Pair with your PC and the local address. Plan preview for List events was observed as Planning & verifying safety policy.",
        "reason": "Confirm preview observed.",
    },
    "WQ-403": {
        "emulator_evidence": "Nested wrong-pin and public-host rejection remain. Follow-up did not repeat those faults.",
        "reason": "Emulator fault observation.",
    },
    "WQ-404": {
        "emulator_evidence": "Nested replay and pin mismatch rejection remain.",
        "reason": "Replay and pin mismatch rejected on emulator.",
    },
    "WQ-405": {
        "emulator_evidence": "Nested cancel-unpaired observation remains.",
        "reason": "Emulator cancel observation.",
    },
    "WQ-406": {
        "emulator_evidence": "After revoke, the app showed Session expired. Pair again. A later challenge restored pairing.",
        "reason": "Revoke then new challenge observed.",
    },
    "WQ-407": {
        "emulator_evidence": "Nested wrong-pin recovery remains. Follow-up re-pair after revoke succeeded.",
        "reason": "Recovery pair observed on emulator.",
    },
    "WQ-408": {
        "emulator_evidence": "Pairing and revoke evidence stored under the follow-up root. Token-at-rest not inspected.",
        "reason": "Reviewer can locate emulator pairing evidence. Not marked verified.",
    },
    "WQ-409": {
        "emulator_evidence": "Fresh Safety scroll/search still hid Grant overlay, Show orb, Hide orb, and Stop orb.",
        "reason": "In-app overlay workflow failed on this emulator. Physical video still required.",
    },
    "WQ-410": {
        "emulator_evidence": "Overlay grant preview remained unreachable after Safety scroll and search.",
        "reason": "Preview of overlay grant was not shown.",
    },
    "WQ-411": {
        "emulator_evidence": "Overlay-denied fallback remained visible. Grant instructions stayed unreachable.",
        "reason": "Usable fallback observed. Clear grant instructions missing from reachable UI.",
    },
    "WQ-412": {
        "emulator_evidence": "Without the accessibility bridge, the stand-in overlay stayed visible on permissioncontroller. Shell start without overlay permission remained denied in the nested run.",
        "reason": "Unauthorized overlay start denied previously. Protected hide depends on the bridge.",
    },
    "WQ-413": {
        "emulator_evidence": "In-app Stop orb remained unreachable. Nested stand-in notification Stop remains the overlay-stop evidence.",
        "reason": "Stand-in only. In-app Stop orb unreachable.",
    },
    "WQ-414": {
        "emulator_evidence": "Stand-in overlay stop was repeated after protected-surface checks.",
        "reason": "Stand-in resume observation.",
    },
    "WQ-415": {
        "emulator_evidence": "SYSTEM_ALERT_WINDOW was allowed during stand-in overlay checks. Safety still hid Show orb.",
        "reason": "Foreground app usable, but overlay controls remained unreachable.",
    },
    "WQ-416": {
        "emulator_evidence": "Follow-up overlay screenshots and window dumps stored. No physical video.",
        "reason": "Emulator/stand-in evidence only.",
    },
    "WQ-417": {
        "emulator_evidence": "Paired session survived follow-up relaunches until owner revoke.",
        "reason": "Background/restore of idle paired session observed.",
    },
    "WQ-418": {
        "emulator_evidence": "List events showed Planning & verifying safety policy / Thinking, then COMPLETED with No events in this Vayu session.",
        "reason": "Plan preview observed for a local command, not a lifecycle script.",
    },
    "WQ-419": {
        "emulator_evidence": "Nested force-stop recovery remains. Follow-up relaunch restored the paired UI after overlay checks.",
        "reason": "Process kill recovery observed.",
    },
    "WQ-420": {
        "emulator_evidence": "Follow-up listening Stop via the in-app Speak control returned Idle. Capture release was not fully traced.",
        "reason": "UI left listening. Resource release not fully traced.",
    },
    "WQ-421": {
        "emulator_evidence": "Typed List events showed Thinking / Planning & verifying safety policy, then COMPLETED. No Stop control appeared. EXECUTING Stop was not observed.",
        "reason": "Cancel/plan path observed. In-flight EXECUTING Stop not observed.",
    },
    "WQ-422": {
        "emulator_evidence": "Recent activity survived follow-up relaunches, including List events COMPLETED.",
        "reason": "Durable UI restore observed on emulator.",
    },
    "WQ-423": {
        "emulator_evidence": "Typed UI remained usable after follow-up relaunch and after session expiry.",
        "reason": "Repeat recovery observed at idle.",
    },
    "WQ-424": {
        "emulator_evidence": "Follow-up lifecycle evidence stored. Not marked verified.",
        "reason": "Emulator evidence only.",
    },
    "WQ-433": {
        "emulator_evidence": "Follow-up kept the debug install, ran ABI and truncated-install faults, and restored the original APK after the arm64 fixture.",
        "reason": "Emulator install path observed. Not a physical approved-device row.",
    },
    "WQ-434": {
        "emulator_evidence": "APK SHA-256 remained 7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8.",
        "reason": "Checksum recorded. Not a device install result by itself.",
    },
    "WQ-435": {
        "result": "PARTIAL_EMULATOR",
        "evidence_kind": "emulator",
        "emulator_evidence": "adb install --abi armeabi-v7a failed with ABI armeabi-v7a not supported on this device. A truncated APK failed with INSTALL_PARSE_FAILED_NOT_APK. The previously installed package remained present and Safety stayed usable.",
        "reason": "Unsupported-target and corrupt-APK faults classified on the emulator. Not a physical install result.",
    },
    "WQ-436": {
        "emulator_evidence": "Follow-up installs used normal adb install. No security-protection override was attempted.",
        "reason": "Normal install path used.",
    },
    "WQ-437": {
        "result": "PARTIAL_EMULATOR",
        "evidence_kind": "emulator",
        "emulator_evidence": "pm install-create succeeded, streamed bytes, and install-abandon returned Success. A killed adb install -r returned -9. The existing package remained present and the UI launched.",
        "reason": "Interrupted install observed on the emulator. Not a physical install result.",
    },
    "WQ-438": {
        "emulator_evidence": "After interrupted install and arm64 fixture restore, the original package launched.",
        "reason": "Post-install state recorded.",
    },
    "WQ-439": {
        "emulator_evidence": "Unsupported ABI install was rejected. Matching x86_64 reinstall restored the original APK.",
        "reason": "Unsupported-target fault introduced and rejected.",
    },
    "WQ-440": {
        "emulator_evidence": "Follow-up packaging fault and interrupt evidence stored. Not marked verified.",
        "reason": "Emulator packaging evidence. Not marked verified.",
    },
    "WQ-449": {
        "emulator_evidence": "TalkBack was enabled and swipes were sent. Accessibility-focused labels were not captured. Overlay remained unreachable. Physical operator still required.",
        "reason": "Emulator TalkBack is not a physical TalkBack result.",
    },
    "WQ-450": {
        "emulator_evidence": "TalkBack preview remains incomplete: swipes did not produce a labeled focus trail.",
        "reason": "Preview of TalkBack coverage is incomplete.",
    },
    "WQ-451": {
        "emulator_evidence": "In-app overlay fault path remained unreachable after Safety scroll.",
        "reason": "In-app overlay path failed.",
    },
    "WQ-452": {
        "emulator_evidence": "settings put enabled VayuAccessibilityBridge for the protected-overlay check. This is not a user-consent grant. Safety still omits the android.accessibility row.",
        "reason": "Stand-in enable only. Surveillance denial was not fully audited.",
        "evidence_kind": "stand-in",
    },
    "WQ-453": {
        "emulator_evidence": "TalkBack Safety dump still lacked overlay Stop.",
        "reason": "Accessible Stop during overlay use was not reached.",
    },
    "WQ-454": {
        "emulator_evidence": "After TalkBack disable, accessibility_enabled returned 0. App remained usable.",
        "reason": "Foreground return observed without TalkBack remaining on.",
    },
    "WQ-455": {
        "emulator_evidence": "Overlay accessibility regression remains blocked by clipped Safety UI. Regression tests failed on the current APK.",
        "reason": "In-app overlay accessibility remains blocked by layout defect.",
    },
    "WQ-456": {
        "emulator_evidence": "Follow-up TalkBack evidence stored. Not a physical audit.",
        "reason": "Emulator evidence only. Not marked verified.",
    },
}


def main() -> None:
    data = json.loads(LEDGER.read_text())
    ids = [row["id"] for row in data["rows"]]
    missing = [i for i in ids if i not in UPDATES]
    extra = [i for i in UPDATES if i not in ids]
    if missing or extra:
        raise SystemExit(f"id mismatch missing={missing} extra={extra}")
    for row in data["rows"]:
        upd = UPDATES[row["id"]]
        if "result" in upd:
            row["result"] = upd["result"]
        if "evidence_kind" in upd:
            row["evidence_kind"] = upd["evidence_kind"]
        if "emulator_evidence" in upd:
            row["emulator_evidence"] = upd["emulator_evidence"]
        if "reason" in upd:
            row["reason"] = upd["reason"]
        row["verified"] = False
        row["physical_device_evidence"] = "None. No physical Android device was attached or observed."
        row["followup_evidence_root"] = FOLLOW
        row["nested_evidence_root"] = NESTED
        row["followup_base_sha"] = "93f0e0b5c4a3abb526339df2f62a6a3017e6cd6f"
    counts = Counter(row["result"] for row in data["rows"])
    data["status"] = "FOLLOWUP_EMULATOR_RUN_RECORDED"
    data["followup"] = {
        "base_sha": "93f0e0b5c4a3abb526339df2f62a6a3017e6cd6f",
        "evidence_root": FOLLOW,
        "nested_evidence_root_kept": NESTED,
        "a2_tip_sha": "19d1d5ae31f13baa5b440830c95d841b6e73abc7",
        "a2_android_tree": "8f05ee59c09034958e8cfe6099b8f72c9142678e",
        "a1_be14_android_tree": "8f05ee59c09034958e8cfe6099b8f72c9142678e",
        "a1_3c3f_android_tree": "3885d96ffb59fbfaa76e48fc73b6c9ff04c9e7fa",
        "corrected_apk_available": False,
        "apk_sha256": "7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8",
        "regression": "4 tests, 4 failures on the current APK",
    }
    data["counts"] = {
        "recorded": len(data["rows"]),
        "verified": sum(1 for row in data["rows"] if row.get("verified")),
        "blocked": counts.get("BLOCKED", 0),
        "fail_emulator": counts.get("FAIL_EMULATOR", 0),
        "not_run_windows_scope": counts.get("NOT_RUN_WINDOWS_SCOPE", 0),
        "observed_emulator": counts.get("OBSERVED_EMULATOR", 0),
        "partial_emulator": counts.get("PARTIAL_EMULATOR", 0),
        "unresolved_physical": counts.get("UNRESOLVED_PHYSICAL", 0),
    }
    if data["counts"]["verified"] != 0:
        raise SystemExit("verified rows are not allowed")
    if data["counts"]["recorded"] != 91:
        raise SystemExit("row count changed")
    LEDGER.write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps(data["counts"], indent=2))


if __name__ == "__main__":
    main()
