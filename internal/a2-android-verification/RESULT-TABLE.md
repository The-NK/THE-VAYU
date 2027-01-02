# Nested Android result table

A2 handoff SHA `5e47abef44add20c32a08077a42d4a1f361af2b3`. Follow-up started from verification SHA `93f0e0b5c4a3abb526339df2f62a6a3017e6cd6f`. Current A2 tip `19d1d5ae31f13baa5b440830c95d841b6e73abc7`. Android tree remains `8f05ee59c09034958e8cfe6099b8f72c9142678e`. APK SHA-256 `7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8`. No corrected APK was available. No row is verified.

Evidence kind is emulator, stand-in, or none. Physical-device evidence is none for every row.

Follow-up evidence: `evidence/followup-20270102T1426Z/`. Nested evidence kept: `evidence/nested-20270102T1325Z/`.

Counts: recorded 91, verified 0, partial 51, fail 11, blocked 13, unresolved physical 8, observed 7, Windows scope 1. Fixture pass updated AT-287 and AT-308 only.

| ID | Result | Kind | Actual result |
| --- | --- | --- | --- |
| AT-020 | PARTIAL_EMULATOR | emulator | Follow-up recaptured Listening quietly and in-app Stop returning Idle. Notification shade still had no Vayu voice notice. Mid-listen RECORD_AUDIO appops ignore was retried; uiau... |
| AT-045 | FAIL_EMULATOR | emulator | Fresh Safety dumps after four swipes still ended at PC control. Grant/Show/Hide/Stop orb stayed absent. Stand-in SHOW_ORB created a 147x147 APPLICATION_OVERLAY. Expand/collapse ... |
| AT-046 | PARTIAL_EMULATOR | emulator | Home still showed the overlay-denied fallback when overlay was denied. Fresh Safety search/scroll did not reveal Grant overlay access. |
| AT-047 | PARTIAL_EMULATOR | stand-in | Stand-in overlay start and later stop were repeated. In-app overlay revoke controls stayed unreachable. |
| AT-048 | PARTIAL_EMULATOR | stand-in | Without VayuAccessibilityBridge, the stand-in 147x147 overlay stayed visible on permissioncontroller. With a settings-put bridge enable, Permission manager hid the overlay (isVi... |
| AT-098 | PARTIAL_EMULATOR | emulator | Same debug APK remained installed. Follow-up listening, Safety, packaging faults, and arm64 fixture launch ran. Unit tests still were not recompiled; AnswerFormatTest.kt was not... |
| AT-159 | PARTIAL_EMULATOR | emulator | TalkBack was enabled (touch exploration on, TalkBack bound). Swipe navigation on Safety and home did not produce accessibility-focused labels in uiautomator dumps or a visible f... |
| AT-274 | FAIL_EMULATOR | emulator | Font scale 1.3 again stacked Sandbox Armed at bounds [920,188][995,511] and clipped Open calendar. TalkBack plus floating flow stayed unreachable. |
| AT-287 | PARTIAL_EMULATOR | emulator | 16/44.1/48 kHz fixtures ran. Duration stayed within 0.005 s after normalized resample. Engine transcribe returned 409 speech_language_not_installed. Android never exposed PCM mic samples. Emulator plus engine stand-in, not a physical microphone. |
| AT-288 | BLOCKED | none | No USB microphone was attached to unplug during recognition. |
| AT-289 | UNRESOLVED_PHYSICAL | none | Emulator RECORD_AUDIO observations remain under AT-020. This row still requires a physical test record. |
| AT-299 | PARTIAL_EMULATOR | emulator | This x86_64 image advertises arm64-v8a and libndk_translation.so. An arm64-only fixture of the same debug APK installed with primaryCpuAbi=arm64-v8a and launched the VAYU UI. Pr... |
| AT-300 | UNRESOLVED_PHYSICAL | none | Physical Android recording and rotation were not available. |
| AT-301 | PARTIAL_EMULATOR | emulator | Follow-up did not repeat force-stop. Nested force-stop relaunch remains the process-kill evidence. |
| AT-308 | BLOCKED | stand-in | Engine inventory recorded. TinyASR packs, Vosk, and Whisper were absent. Corpus fixture IDs were submitted; quality/latency/resource scores cannot be produced without a second runnable engine. |
| AT-309 | PARTIAL_EMULATOR | emulator | dumpsys meminfo recorded TOTAL PSS 123501 kB before trim and 122250 kB after RUNNING_CRITICAL. Process stayed alive and the typed UI stayed usable. No on-device transcription pa... |
| AT-310 | PARTIAL_EMULATOR | emulator | Follow-up did not repeat the offline typed command. Nested offline List events handling remains the recorded observation. |
| AT-320 | OBSERVED_EMULATOR | emulator | Overlay denial fallback remained visible on the home screen during follow-up. |
| AT-321 | PARTIAL_EMULATOR | emulator | Follow-up listening showed Listening quietly. In-app Speak tap returned Idle. Shade still had no Vayu voice notification and no Stop. |
| AT-322 | PARTIAL_EMULATOR | emulator | Follow-up did not repeat battery saver. Nested battery-saver observation remains. |
| AT-323 | OBSERVED_EMULATOR | emulator | Nested replay rejection remains. Follow-up revoke then re-pair used a fresh challenge and later restored a paired session. |
| AT-326 | NOT_RUN_WINDOWS_SCOPE | none | Windows NVDA was not run. |
| AT-327 | FAIL_EMULATOR | emulator | TalkBack Safety dump still ended at PC control. Grant/Show/Hide/Stop orb were absent. |
| AT-328 | FAIL_EMULATOR | emulator | Regression test at font scale 1.3 failed: Sandbox Armed width 75 height 323; Open calendar missing from the dump. |
| AT-368 | FAIL_EMULATOR | emulator | 130 percent text still clipped Sandbox Armed and Open calendar. Telugu locale remains absent. |
| AX-27.3 | PARTIAL_EMULATOR | emulator | Mic-off banner still appeared and typing remained available. Overlay grant UI stayed unreachable. Regression counted the mic-off banner twice. |
| EXEC-140 | BLOCKED | none | No JNI bridge. Unit tests were not patched. |
| EXEC-143 | PARTIAL_EMULATOR | emulator | Follow-up reinstalled an arm64 fixture and restored the original APK. No old-pack upgrade fixture was used. |
| EXEC-154 | UNRESOLVED_PHYSICAL | none | Physical CPU/battery telemetry was not collected. |
| EXEC-169 | BLOCKED | stand-in | Clean CI dependency report was not produced on this verification branch. |
| EXEC-173 | UNRESOLVED_PHYSICAL | none | Physical clean install was not performed. |
| EXEC-174 | PARTIAL_EMULATOR | emulator | Same-version reinstall during AT-299 restore kept the installed package. Cross-version upgrade was not run. |
| EXEC-178 | FAIL_EMULATOR | emulator | Follow-up listening and the regression shade dump showed no Vayu speech notification and no Stop. |
| EXEC-181 | OBSERVED_EMULATOR | emulator | Follow-up revoke produced Session expired. Pair again. A later pair restored List events COMPLETED. |
| EXEC-193 | PARTIAL_EMULATOR | emulator | TalkBack swipe trail on this follow-up did not yield labeled accessibility focus. Nested dumps still show core labels. This is not an audio swipe review. |
| EXEC-197 | PARTIAL_EMULATOR | emulator | Speak control stayed labeled. Accidental Listening was not observed in idle dumps. |
| EXEC-311 | PARTIAL_EMULATOR | emulator | Owner DELETE /devices/{id} revoked four android devices. The next List events command showed Session expired. Pair again. A later pair restored the command UI. No Windows stagin... |
| EXEC-330 | BLOCKED | none | Windows client was not used. |
| EXEC-334 | PARTIAL_EMULATOR | emulator | Follow-up TalkBack dumps and screenshots stored. Not marked verified. |
| WQ-097 | UNRESOLVED_PHYSICAL | none | Requires consented Android hardware mic switch/disconnect. |
| WQ-098 | UNRESOLVED_PHYSICAL | none | Same physical hardware fixture as WQ-097. |
| WQ-099 | UNRESOLVED_PHYSICAL | none | Physical hardware fixture. Emulator OS mic deny is recorded under AX-27.3, not as this physical row. |
| WQ-100 | UNRESOLVED_PHYSICAL | none | Physical hardware fixture. |
| WQ-393 | BLOCKED | none | Needs paired Android and Windows clients. |
| WQ-394 | BLOCKED | none | Needs paired Android and Windows clients. |
| WQ-395 | BLOCKED | none | Needs paired Android and Windows clients. |
| WQ-396 | BLOCKED | none | Needs paired Android and Windows clients. Unpaired Android UI was pairing-only. |
| WQ-397 | BLOCKED | none | Needs paired Android and Windows clients. |
| WQ-398 | BLOCKED | none | Needs paired Android and Windows clients. |
| WQ-399 | BLOCKED | none | Needs paired Android and Windows clients. |
| WQ-400 | BLOCKED | none | Needs Windows state evidence. |
| WQ-401 | OBSERVED_EMULATOR | emulator | Follow-up revoke and re-pair reused the local HTTPS engine. Token-at-rest was not inspected. |
| WQ-402 | PARTIAL_EMULATOR | emulator | Follow-up pairing dialog showed Pair with your PC and the local address. Plan preview for List events was observed as Planning & verifying safety policy. |
| WQ-403 | OBSERVED_EMULATOR | emulator | Nested wrong-pin and public-host rejection remain. Follow-up did not repeat those faults. |
| WQ-404 | OBSERVED_EMULATOR | emulator | Nested replay and pin mismatch rejection remain. |
| WQ-405 | OBSERVED_EMULATOR | emulator | Nested cancel-unpaired observation remains. |
| WQ-406 | PARTIAL_EMULATOR | emulator | After revoke, the app showed Session expired. Pair again. A later challenge restored pairing. |
| WQ-407 | PARTIAL_EMULATOR | emulator | Nested wrong-pin recovery remains. Follow-up re-pair after revoke succeeded. |
| WQ-408 | PARTIAL_EMULATOR | emulator | Pairing and revoke evidence stored under the follow-up root. Token-at-rest not inspected. |
| WQ-409 | FAIL_EMULATOR | emulator | Fresh Safety scroll/search still hid Grant overlay, Show orb, Hide orb, and Stop orb. |
| WQ-410 | FAIL_EMULATOR | emulator | Overlay grant preview remained unreachable after Safety scroll and search. |
| WQ-411 | PARTIAL_EMULATOR | emulator | Overlay-denied fallback remained visible. Grant instructions stayed unreachable. |
| WQ-412 | PARTIAL_EMULATOR | emulator | Without the accessibility bridge, the stand-in overlay stayed visible on permissioncontroller. Shell start without overlay permission remained denied in the nested run. |
| WQ-413 | PARTIAL_EMULATOR | stand-in | In-app Stop orb remained unreachable. Nested stand-in notification Stop remains the overlay-stop evidence. |
| WQ-414 | PARTIAL_EMULATOR | stand-in | Stand-in overlay stop was repeated after protected-surface checks. |
| WQ-415 | FAIL_EMULATOR | emulator | SYSTEM_ALERT_WINDOW was allowed during stand-in overlay checks. Safety still hid Show orb. |
| WQ-416 | PARTIAL_EMULATOR | emulator | Follow-up overlay screenshots and window dumps stored. No physical video. |
| WQ-417 | PARTIAL_EMULATOR | emulator | Paired session survived follow-up relaunches until owner revoke. |
| WQ-418 | PARTIAL_EMULATOR | emulator | List events showed Planning & verifying safety policy / Thinking, then COMPLETED with No events in this Vayu session. |
| WQ-419 | PARTIAL_EMULATOR | emulator | Nested force-stop recovery remains. Follow-up relaunch restored the paired UI after overlay checks. |
| WQ-420 | PARTIAL_EMULATOR | emulator | Follow-up listening Stop via the in-app Speak control returned Idle. Capture release was not fully traced. |
| WQ-421 | PARTIAL_EMULATOR | emulator | Typed List events showed Thinking / Planning & verifying safety policy, then COMPLETED. No Stop control appeared. EXECUTING Stop was not observed. |
| WQ-422 | PARTIAL_EMULATOR | emulator | Recent activity survived follow-up relaunches, including List events COMPLETED. |
| WQ-423 | PARTIAL_EMULATOR | emulator | Typed UI remained usable after follow-up relaunch and after session expiry. |
| WQ-424 | PARTIAL_EMULATOR | emulator | Follow-up lifecycle evidence stored. Not marked verified. |
| WQ-433 | PARTIAL_EMULATOR | emulator | Follow-up kept the debug install, ran ABI and truncated-install faults, and restored the original APK after the arm64 fixture. |
| WQ-434 | PARTIAL_EMULATOR | stand-in | APK SHA-256 remained 7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8. |
| WQ-435 | PARTIAL_EMULATOR | emulator | adb install --abi armeabi-v7a failed with ABI armeabi-v7a not supported on this device. A truncated APK failed with INSTALL_PARSE_FAILED_NOT_APK. The previously installed packag... |
| WQ-436 | PARTIAL_EMULATOR | emulator | Follow-up installs used normal adb install. No security-protection override was attempted. |
| WQ-437 | PARTIAL_EMULATOR | emulator | pm install-create succeeded, streamed bytes, and install-abandon returned Success. A killed adb install -r returned -9. The existing package remained present and the UI launched. |
| WQ-438 | PARTIAL_EMULATOR | emulator | After interrupted install and arm64 fixture restore, the original package launched. |
| WQ-439 | PARTIAL_EMULATOR | emulator | Unsupported ABI install was rejected. Matching x86_64 reinstall restored the original APK. |
| WQ-440 | PARTIAL_EMULATOR | emulator | Follow-up packaging fault and interrupt evidence stored. Not marked verified. |
| WQ-449 | PARTIAL_EMULATOR | emulator | TalkBack was enabled and swipes were sent. Accessibility-focused labels were not captured. Overlay remained unreachable. Physical operator still required. |
| WQ-450 | PARTIAL_EMULATOR | emulator | TalkBack preview remains incomplete: swipes did not produce a labeled focus trail. |
| WQ-451 | FAIL_EMULATOR | emulator | In-app overlay fault path remained unreachable after Safety scroll. |
| WQ-452 | PARTIAL_EMULATOR | stand-in | settings put enabled VayuAccessibilityBridge for the protected-overlay check. This is not a user-consent grant. Safety still omits the android.accessibility row. |
| WQ-453 | PARTIAL_EMULATOR | emulator | TalkBack Safety dump still lacked overlay Stop. |
| WQ-454 | PARTIAL_EMULATOR | emulator | After TalkBack disable, accessibility_enabled returned 0. App remained usable. |
| WQ-455 | FAIL_EMULATOR | emulator | Overlay accessibility regression remains blocked by clipped Safety UI. Regression tests failed on the current APK. |
| WQ-456 | PARTIAL_EMULATOR | emulator | Follow-up TalkBack evidence stored. Not a physical audit. |
