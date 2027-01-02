# Nested Android result table

A2 SHA `5e47abef44add20c32a08077a42d4a1f361af2b3`. Android tree `8f05ee59c09034958e8cfe6099b8f72c9142678e`. APK SHA-256 `7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8`. No row is verified.

Evidence kind is emulator, stand-in, or none. Physical-device evidence is none for every row.

| ID | Result | Kind | Actual result |
| --- | --- | --- | --- |
| AT-020 | PARTIAL_EMULATOR | emulator | Listening observed; OS mic revoke killed the process; relaunch was Idle. |
| AT-045 | FAIL_EMULATOR | emulator | Show orb unreachable; stand-in overlay window existed; expand panel not observed. |
| AT-046 | PARTIAL_EMULATOR | emulator | Overlay-denied fallback shown; Grant overlay UI unreachable. |
| AT-047 | PARTIAL_EMULATOR | stand-in | Overlay revoke stopped the stand-in service; app stayed usable. |
| AT-048 | PARTIAL_EMULATOR | stand-in | Lock screen was black; Settings splash showed a bottom-right overlay tile. |
| AT-098 | PARTIAL_EMULATOR | emulator | APK installed and launched; text and listening ran; unit tests did not compile. |
| AT-159 | PARTIAL_EMULATOR | emulator | TalkBack enabled; overlay controls not discoverable; not a manual device audit. |
| AT-274 | FAIL_EMULATOR | emulator | Large text clipped; floating flow unreachable. |
| AT-287 | BLOCKED | none | Sample-rate fixtures not run. |
| AT-288 | BLOCKED | none | No USB mic to unplug. |
| AT-289 | UNRESOLVED_PHYSICAL | none | Physical revoke record still required. |
| AT-299 | BLOCKED | stand-in | APK has arm64 lib; this image is x86_64; no arm64 load. |
| AT-300 | UNRESOLVED_PHYSICAL | none | Physical rotation during speech still required. |
| AT-301 | PARTIAL_EMULATOR | emulator | force-stop and relaunch restored paired UI. |
| AT-308 | BLOCKED | none | Engine comparison corpus not run. |
| AT-309 | PARTIAL_EMULATOR | emulator | trim-memory left the app usable; no memory profile. |
| AT-310 | PARTIAL_EMULATOR | emulator | Offline typed command stayed unverified; local model workflow not shown. |
| AT-320 | OBSERVED_EMULATOR | emulator | Overlay denied; composer remained usable. |
| AT-321 | PARTIAL_EMULATOR | emulator | No voice notification Stop during listening. |
| AT-322 | PARTIAL_EMULATOR | emulator | Battery saver left the app usable; no limitation text. |
| AT-323 | OBSERVED_EMULATOR | emulator | Android replay of a consumed code was rejected. |
| AT-326 | NOT_RUN_WINDOWS_SCOPE | none | Windows NVDA is out of this run. |
| AT-327 | FAIL_EMULATOR | emulator | TalkBack could not reach in-app orb Stop. |
| AT-328 | FAIL_EMULATOR | emulator | 130 percent text clipped Sandbox Armed. |
| AT-368 | FAIL_EMULATOR | emulator | Enlarged Android text clipped required chrome; Telugu locale absent. |
| AX-27.3 | PARTIAL_EMULATOR | emulator | Mic and overlay deny kept typing available; overlay grant UI missing. |
| EXEC-140 | BLOCKED | none | No JNI bridge; unit tests did not compile. |
| EXEC-143 | PARTIAL_EMULATOR | emulator | install -r kept pairing; no old-pack fixture. |
| EXEC-154 | UNRESOLVED_PHYSICAL | none | Physical CPU/battery telemetry required. |
| EXEC-169 | BLOCKED | stand-in | Clean CI dependency report still required. |
| EXEC-173 | UNRESOLVED_PHYSICAL | none | Physical clean install still required. |
| EXEC-174 | PARTIAL_EMULATOR | emulator | Same-version reinstall kept recent activity. |
| EXEC-178 | FAIL_EMULATOR | emulator | Listening showed no Vayu speech notification or Stop. |
| EXEC-181 | OBSERVED_EMULATOR | emulator | Fresh emulator pair succeeded. |
| EXEC-193 | PARTIAL_EMULATOR | emulator | TalkBack dump showed core labels; no audio swipe audit. |
| EXEC-197 | PARTIAL_EMULATOR | emulator | Speak control stayed labeled; no accidental Listening in the dump. |
| EXEC-311 | PARTIAL_EMULATOR | emulator | Pair observed; owner revoke not exercised. |
| EXEC-330 | BLOCKED | none | Windows client required. |
| EXEC-334 | PARTIAL_EMULATOR | emulator | TalkBack dump recorded; not marked verified. |
| WQ-097 | UNRESOLVED_PHYSICAL | none | Physical audio-device fixture required. |
| WQ-098 | UNRESOLVED_PHYSICAL | none | Physical audio-device fixture required. |
| WQ-099 | UNRESOLVED_PHYSICAL | none | Physical audio-device fixture required. |
| WQ-100 | UNRESOLVED_PHYSICAL | none | Physical audio-device fixture required. |
| WQ-393 | BLOCKED | none | Windows client required. |
| WQ-394 | BLOCKED | none | Windows client required. |
| WQ-395 | BLOCKED | none | Windows client required. |
| WQ-396 | BLOCKED | none | Windows client required. |
| WQ-397 | BLOCKED | none | Windows client required. |
| WQ-398 | BLOCKED | none | Windows client required. |
| WQ-399 | BLOCKED | none | Windows client required. |
| WQ-400 | BLOCKED | none | Windows client required. |
| WQ-401 | OBSERVED_EMULATOR | emulator | HTTPS pair and task UI opened. |
| WQ-402 | PARTIAL_EMULATOR | emulator | Confirm dialog previewed address and account. |
| WQ-403 | OBSERVED_EMULATOR | emulator | Wrong pin and public host rejected; no TLS bypass. |
| WQ-404 | OBSERVED_EMULATOR | emulator | Replay and pin mismatch rejected. |
| WQ-405 | OBSERVED_EMULATOR | emulator | Cancel left the app unpaired. |
| WQ-406 | PARTIAL_EMULATOR | emulator | After cancel, a new challenge paired. |
| WQ-407 | PARTIAL_EMULATOR | emulator | After wrong pin, a valid pair succeeded. |
| WQ-408 | PARTIAL_EMULATOR | emulator | Pairing evidence stored; token-at-rest not inspected. |
| WQ-409 | FAIL_EMULATOR | emulator | In-app overlay grant/show unreachable. |
| WQ-410 | FAIL_EMULATOR | emulator | Overlay grant preview not reachable. |
| WQ-411 | PARTIAL_EMULATOR | emulator | Deny kept the app usable; grant instructions unreachable. |
| WQ-412 | PARTIAL_EMULATOR | emulator | No orb without permission; shell start denied. |
| WQ-413 | PARTIAL_EMULATOR | stand-in | Stand-in notification Stop ended the orb service. |
| WQ-414 | PARTIAL_EMULATOR | stand-in | After revoke, relaunch showed no orb. |
| WQ-415 | FAIL_EMULATOR | emulator | Settings showed overlay Allowed; Safety still hid Show orb. |
| WQ-416 | PARTIAL_EMULATOR | emulator | Emulator/stand-in overlay evidence stored; no physical video. |
| WQ-417 | PARTIAL_EMULATOR | emulator | Background and restore kept the paired session. |
| WQ-418 | PARTIAL_EMULATOR | emulator | Plan preview for List events observed. |
| WQ-419 | PARTIAL_EMULATOR | emulator | force-stop recovery observed. |
| WQ-420 | PARTIAL_EMULATOR | emulator | Listening stop returned Idle; capture release not fully traced. |
| WQ-421 | PARTIAL_EMULATOR | emulator | Plan Cancel visible; EXECUTING Stop not observed. |
| WQ-422 | PARTIAL_EMULATOR | emulator | force-stop relaunch restored recent activity. |
| WQ-423 | PARTIAL_EMULATOR | emulator | After kill, typed UI remained usable. |
| WQ-424 | PARTIAL_EMULATOR | emulator | Lifecycle evidence stored. |
| WQ-433 | PARTIAL_EMULATOR | emulator | Install, reinstall, uninstall observed on emulator. |
| WQ-434 | PARTIAL_EMULATOR | stand-in | APK checksum and version recorded. |
| WQ-435 | BLOCKED | none | Unsupported ABI/SDK fault not injected. |
| WQ-436 | PARTIAL_EMULATOR | emulator | Normal adb install used. |
| WQ-437 | BLOCKED | none | Install was not interrupted. |
| WQ-438 | PARTIAL_EMULATOR | emulator | Reinstall state recorded. |
| WQ-439 | PARTIAL_EMULATOR | emulator | Same APK reinstalled on matching ABI. |
| WQ-440 | PARTIAL_EMULATOR | emulator | Packaging evidence stored. |
| WQ-449 | PARTIAL_EMULATOR | emulator | Emulator TalkBack labels present; physical operator still required. |
| WQ-450 | PARTIAL_EMULATOR | emulator | TalkBack preview incomplete. |
| WQ-451 | FAIL_EMULATOR | emulator | In-app overlay fault path unreachable. |
| WQ-452 | PARTIAL_EMULATOR | stand-in | Accessibility bridge enabled via settings put, not consent UI. |
| WQ-453 | PARTIAL_EMULATOR | emulator | Overlay Stop not reachable under TalkBack. |
| WQ-454 | PARTIAL_EMULATOR | emulator | After mic revoke kill, relaunch was Idle. |
| WQ-455 | FAIL_EMULATOR | emulator | Overlay intercept regression blocked by clipped Safety UI. |
| WQ-456 | PARTIAL_EMULATOR | emulator | TalkBack evidence stored; not a physical audit. |
