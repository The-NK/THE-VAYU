# Agent A module backlog

Base: `0d4115d51b8c6ddfb092f4f061d6ae1c899c0833`. PR #10. Release stays **NOT READY**. Central AX ledger and historical ledgers stay unchanged. `docs/parallel/native-ledger.csv` records accelerator evidence. No row is marked verified by this backlog.

## Ledger reconciliation

`docs/parallel/native-ledger.csv` has 2339 rows. Agent A is lead on 1380 of them: 1370 `NOT_RUN`, 8 `IMPLEMENTED_NOT_VERIFIED`, 2 `BLOCKED`. Agent B is lead on 959 `NOT_RUN` rows. Those counts are a reconciliation snapshot, not a verification result.

Agent A lead rows still waiting on evidence or a blocker:

| ID | Status | Next concrete step | Evidence destination |
| --- | --- | --- | --- |
| BX-047 | IMPLEMENTED_NOT_VERIFIED | Lock and protected OS boundary remain blocked on this VM. Do not trigger a real lock screen. | `docs/parallel/native-progress.md` |
| BX-048 | IMPLEMENTED_NOT_VERIFIED | Repeat on the installed candidate only when an install is authorized. Do not replace the installed app. | `docs/parallel/native-progress.md` |
| BX-050 | IMPLEMENTED_NOT_VERIFIED | Installed same-title focus case remains open until an authorized install. | `docs/parallel/native-progress.md` |
| BX-066 | IMPLEMENTED_NOT_VERIFIED | Installed Undo and monitor cases remain open. Second display is unavailable. | `docs/parallel/native-progress.md` |
| AX-06.2 | IMPLEMENTED_NOT_VERIFIED | Installed two-Notes reproduction remains open. | `docs/parallel/native-progress.md` |
| AX-08.2 | IMPLEMENTED_NOT_VERIFIED | Remaining acknowledgement-loss cuts need the installed candidate. | `docs/parallel/native-progress.md` |
| AX-08.3 | IMPLEMENTED_NOT_VERIFIED | Agent C observes installed J04. Do not replace the installed app. | Agent C |
| AX-09.1 | IMPLEMENTED_NOT_VERIFIED | Repeat Stop timing on the installed candidate. Keep `live_9` at 100 ms. | `docs/parallel/native-progress.md` |
| BX-024 | BLOCKED | Microphone and installed lifecycle observation are unavailable. Do not re-probe. | `docs/parallel/native-progress.md` |
| AX-27.1 | BLOCKED | Android runtime is unavailable. Do not install the APK. | `docs/parallel/native-progress.md` |

After the accelerator wave on `e566dc8`, Agent A has 1353 `NOT_RUN`, 25 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. Seventeen rows moved to `IMPLEMENTED_NOT_VERIFIED` with browser or stand-in evidence. No row is marked verified. Hardware-independent product work continues against `docs/contract.txt`.

## Already preserved

- Origin allowlist includes `https://tauri.localhost`
- Overlay revocation stops the Android overlay service in code
- Desktop session resume stores a DPAPI token and does not save the pairing key
- PC control starts disabled after process start
- Wake stays off
- Playback enters Speaking when speech starts, and Stop ends that playback
- Command-surface idle prompt, voice phases, and Stop, Pause, and Resume follow the display catalog

## Executable packages

Each package names the product change, the test criterion, and the evidence destination. A worker inspects first and changes code only for a genuine defect.

| ID | Module | Product change | Test criterion | Evidence destination |
| --- | --- | --- | --- | --- |
| W1 | Windows runtime | Fix a hardware-independent defect in session resume, leftover writes, shortcut registration failure, tray recovery, crash recovery, or saved overlay visibility. If inspection finds none, record that and make no native change. | `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop`. Run the live suite only if typing, click, Undo, or Stop behavior changes. Keep `live_9` at 100 ms. | `internal/windows-module-checkpoint.md` |
| A1 | Android lifecycle | Fix a hardware-independent defect in pairing, reconnect, permission revocation state, secure storage, configuration recovery, failed reads, or notification privacy. Keep the AT-306 finding unless source shows capture can survive a hidden main window. | `android\gradlew.bat testDebugUnitTest --offline --rerun-tasks`. Preserve 90 tests, 0 failures, 1 skip unless new coverage replaces that count. Do not install the APK. | `internal/android-module-checkpoint.md` |
| V1 | Voice control | Fix a hardware-independent defect in capture cancel, playback Stop, stale callbacks, or English, Hindi, Telugu, and Hinglish draft handling. Do not enable wake. Do not claim server-side research cancel. | `node desktop/voice_gates.mjs` with Edge. Wake stays off. | `internal/voice-module-checkpoint.md` |
| U1 | UI and accessibility | Move remaining settings headings and primary navigation labels into the display catalog. English labels used by current tests stay the same. Fix a keyboard, contrast, motion, scale, or narrow-layout defect if inspection finds one. | `npm run typecheck` and `desktop/session_state.mjs` with Edge. Do not raise the 5000 ms timeout. Diamond runs after the coordinator rebuilds the 8080 client. | `internal/ui-module-checkpoint.md` |
| S1 | Security and permissions | Fix a hardware-independent defect in stale session replies, account isolation, permission revocation, or secret redaction. Do not weaken the permission policy: routine positioning may proceed; typing, clicking, and closing still ask first. | `npm run typecheck` and `node desktop/security_client.mjs`. Run `desktop/security_native.mjs` only when port 5173 is free. | `internal/security-module-checkpoint.md` |

## Joint dependency

Agent B head is now `d2507e20f57c177901b88227de475b68e038741a`. The commits since `e1517e1` did not change the research cancel interface. `research/search.py` is unchanged from `e1517e1`. On that source, a live query stores a `running` record before provider work, and `cancel()` still requires that stored record. `/research/query` still returns the research id only when the request finishes, and the desktop client has no in-flight id to cancel. This branch's own engine still stores the record when the query returns. Agent A does not edit Agent B. Client abort and late-result ignore stay in place until B exposes the in-flight id.

The local engine on this branch was not re-tested for that B change. Do not treat the B source read as a live cancel observation.

## External blockers

Recorded once. Do not re-probe on this VM.

- Android device or emulator, firmware virtualization false
- Microphone, second display, NVDA, TalkBack, real lock screen, real presentation mode
- Docker and self-hosted workers were absent on the earlier probe
- `VAYU_TESTER_KEY` is unset, so `pairing_lifecycle.mjs` stays unrun
- Installed Windows app is not replaced from this branch

## Resume

Continue from the latest recovery head on `cursor/native-product-agent-a-be14`. Integrate a worker commit only after an independent rerun. Then select the next executable package. Release stays **NOT READY**.

## Package status

- W1: inspection on `7a67943` found no new hardware-independent native defect. Coordinator rerun of `cargo test --bin vayu-desktop`: 44 passed, 0 failed, 38 ignored. Checkpoint integrated. Live suite not rerun. `live_9` stays 100 ms.
- V1: inspection on `7a67943` found no new hardware-independent voice defect. Coordinator rerun of `desktop/voice_gates.mjs`: 51 passed. Checkpoint integrated. Stand-in recognition is not microphone evidence.
- U1: settings headings and primary navigation now follow the display catalog. English labels stay the same. Coordinator typecheck passed. `desktop/session_state.mjs` passed 22 on the UI tree and again on the integrated tree after one first-case 5000 ms timeout. The timeout was not raised. Diamond passed on the rebuilt `http://127.0.0.1:8080` client. Integrated voice gates passed 51 after that change.
- S1: inspection on `7a67943` found no remaining hardware-independent defect in the owned security files. Coordinator typecheck passed. `security_client.mjs` passed 16. `security_native.mjs` passed 5. Checkpoint integrated. `pairing_lifecycle.mjs` stayed unrun because `VAYU_TESTER_KEY` is unset.
- A1: a 401 during a Safety toggle, memory wipe, task action, cancel, confirmation, plan execute, or audit reverse now signs out and does not invent completion. Coordinator Android unit tests: 92 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- S2: inspection on `f528890` found no remaining owned-file defect where an account switch, permission revocation, or engine error leaves the previous account's data or a secret visible. Coordinator typecheck passed. `security_client.mjs` passed 16. `security_native.mjs` passed 5. Checkpoint integrated. No product change.
- U2: Display language, Search settings, the other test-used settings field labels, header status, Single-owner session, and Go to Assistant now follow the display catalog. English labels stay the same. Coordinator typecheck passed. Session-state passed 22 on the UI tree and again on the integrated tree. Diamond passed on the rebuilt 8080 client. Integrated voice gates passed 51 on the rerun after one pairing-screen timeout. The timeout was not raised.
- A2: a failed confirmation or plan reply now keeps the shown card, marks it uncertain, and does not invent completion. A 401 on the newly covered actions signs out. Coordinator Android unit tests: 102 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. APK was not installed.
- W2: inspection on `f528890` found no new hardware-independent native orb defect. Coordinator cargo rerun: 44 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms.
- S3: client coverage now checks that device-list and permission reads fail closed after sign-out and discard a late body after a newer sign-in. No product change. Coordinator typecheck passed. `security_client.mjs` passed 19 on the worker tree and again on the integrated tree.
- S4: memory, audit, reminder, and capability reads fail closed after sign-out, discard a late body after a newer sign-in, and redact the session token from those engine errors. No product change. Coordinator typecheck passed. `security_client.mjs` passed 22 on the worker tree and again on the integrated tree. `security_native.mjs` passed 5. `pairing_lifecycle.mjs` stayed unrun because `VAYU_TESTER_KEY` is unset.
- W3: inspection on `cd96abe` found no hardware-independent defect where a failed native session load or shortcut registration leaves the client claiming a live session or a working shortcut. Coordinator cargo rerun on the Windows tree: 44 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms.
- U3: High contrast, RTL layout, Output device, TTS voice, Local TTS voice, Playback speed, and the remaining command-palette Go to labels now follow the display catalog. English labels stay the same. Coordinator typecheck passed on the UI tree and again on the integrated tree. Session-state passed 22 on the UI tree. The integrated session-state rerun passed 22 after one first-case 5000 ms timeout. The timeout was not raised. Diamond passed on the rebuilt 8080 client.
- A3: a lost command reply still shows the honest unverified stub and keeps previously shown work. A later successful reply for that same command now drops the stub. Coordinator Android unit tests: 104 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- V2: speech language labels and voice announcements now follow the display locale. English labels stay the same. The display-locale gate selects Display language by the name on the page. Coordinator typecheck passed. Voice gates passed 52 on the voice tree and again on the integrated tree. Session-state passed 22 after that integration. Diamond passed on the rebuilt 8080 client. Wake stayed off. Stand-in recognition is not microphone evidence.
- S5: export, diagnostics, provider, routine, security-status, and owner-credential reads fail closed after sign-out and discard a late body after a newer sign-in. An owner-credential engine error does not expose a secret. No product change. Coordinator typecheck passed. `security_client.mjs` passed 25 on the worker tree and again on the integrated tree. `security_native.mjs` was not rerun because product code did not change.
- U4: Default agent mode, Microphone test, Show floating voice orb, Accessibility high contrast, and Accessibility theme mode now follow the display catalog. English labels stay the same. Coordinator typecheck passed. Session-state passed 22 on the UI tree. The integrated session-state pass came after two first-case 5000 ms timeouts. The timeout was not raised. Diamond passed on the rebuilt 8080 client.
- A4: a cancel, undo, window choice, or verify reply is accepted only when the HTTP status succeeded and the body names a task and a status. An unreadable reply keeps the shown card and does not invent completion. A 401 still signs out. Coordinator Android unit tests: 119 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- V3: unnamed microphone and speaker fallbacks refresh when the display locale changes. The research cancel comment now matches the Agent B source read. Client abort and late-result ignore stay. Coordinator typecheck passed. Voice gates passed 53 on the voice tree and again on the integrated tree. Session-state passed 22 after that integration. Wake stayed off. Stand-in recognition is not microphone evidence.
- W4: a failed `native.json` save now restores the previous in-memory setting. A failed keyboard-place save restores the saved free-place flag and returns the save error. Coordinator cargo rerun: 48 passed, 0 failed, 38 ignored, on the Windows tree and again on the integrated tree. Live suite not rerun. `live_9` stays 100 ms.
- S6: preference, forget, wipe, reminder, permission, and audit-reverse mutations fail closed after sign-out and discard a late body after a newer sign-in. No product change. Coordinator typecheck passed. `security_client.mjs` passed 27 on the security tree and again on the integrated tree. `security_native.mjs` was not rerun because product code did not change.
- W5: inspection on `7f9e2ca` found no hardware-independent defect where a failed settle or restore save leaves memory treating the unsaved place as current. Coordinator cargo rerun on the Windows tree: 48 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- U5: Test mic, Testing…, Settings mic meter, Default mode, Accessibility density, Accessibility text scale, and Accessibility reduced motion now follow the display catalog. English labels stay the same. Coordinator typecheck passed. Session-state passed 22 on the UI tree. The integrated session-state pass came after one first-case 5000 ms timeout. The timeout was not raised. Diamond passed on the rebuilt 8080 client.
- A5: a command, confirmation, plan execute, task read, or task list is accepted only when the reply names a task and a status. An unreadable command stays the offline unverified stub. An unreadable list item fails the list read instead of inventing a restored card. Coordinator Android unit tests: 129 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- V4: ResearchPanel labels and the stop and unavailable notices now follow the display locale. English strings used by the voice gates stay the same. Client abort and late-result ignore stay. Coordinator typecheck passed. Voice gates passed 54 on the voice tree and again on the integrated tree. Session-state passed 22 after that integration. Diamond passed on the rebuilt 8080 client. Wake stayed off. Stand-in recognition is not microphone evidence.
- U6: Settings sections, Show floating orb, Orb snap edge, Snap edge, Always on top, Telemetry opt-out, and Keep drafts on error now follow the display catalog. English labels stay the same. Coordinator typecheck passed. Session-state passed 22 on the UI tree. The integrated session-state pass came after one first-case 5000 ms timeout. The timeout was not raised. Diamond passed on the rebuilt 8080 client.
- A6: a successful `/memory` body of `{}` keeps shown memory, and a successful `/security/status` body of `{}` keeps the shown dashboard. Named empty memory arrays may still clear the list. A 401 still signs out. Coordinator Android unit tests: 133 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- V5: the remaining research error notices and the re-synthesize revision notice now follow the display locale. The first independent voice-gate run failed because the new case read the research-mode alert before the revision notice arrived. The gate now waits for that revision notice. Coordinator typecheck passed. Voice gates passed 55 on the voice tree and again on the integrated tree. Session-state passed 22 after that integration. Diamond passed on the rebuilt 8080 client. Wake stayed off. Stand-in recognition is not microphone evidence.
- W6: a failed visibility or always-on-top save returns the save error and restores the window to the last saved flags. Coordinator cargo rerun: 49 passed, 0 failed, 38 ignored, on the Windows tree and again on the integrated tree. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- S7: routine, reminder, desktop poll and result, memory setting, clear, device revoke, provider check, and the remaining owner calls fail closed after sign-out and discard a late body after a newer sign-in. An owner mutation error does not expose a secret just sent. No product change. Coordinator typecheck passed. `security_client.mjs` passed 32 on the security tree and again on the integrated tree. `security_native.mjs` was not rerun because product code did not change.
- S8: task, pairing, model, and owner-impact calls fail closed after sign-out and discard a late body after a newer sign-in. No product change. Coordinator typecheck passed. `security_client.mjs` passed 34 on the security tree and again on the integrated tree. `security_native.mjs` was not rerun because product code did not change.
- W7: a failed settle or restore place save puts the window back to the pre-move place. Coordinator cargo rerun: 50 passed, 0 failed, 38 ignored, on the Windows tree and again on the integrated tree. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- U7: Opt out of optional telemetry, Keep unsent draft on error, Active provider, Measured latency, Paired devices, Capability inventory, Hide code, Export personal data, Clear session history, and Wipe memory now follow the display catalog. English labels stay the same. Coordinator typecheck passed. Session-state passed 22 on the UI tree. The integrated session-state pass came after one first-case 5000 ms timeout. The timeout was not raised. Diamond passed on the rebuilt 8080 client, bundle `index-BMPEXB5G.js`.
- V6: research helper errors now follow the display locale. The gate waits for each notice's own text. English strings stay the same. Coordinator typecheck passed. Voice gates passed 56 on the voice tree and again on the integrated tree. Wake stayed off. Stand-in recognition is not microphone evidence.
- A7: a missing, blank, or spaces-only pairing token no longer claims a live session. A 401 pairing stays unpaired. A valid non-empty token still pairs. Coordinator Android unit tests: 139 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- W8: a failed keyboard nudge save puts the window back to the pre-nudge place. Coordinator cargo rerun: 50 passed, 0 failed, 38 ignored, on the Windows tree and again on the integrated tree. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- S9: research, transcribe, version, session, and logout calls fail closed after sign-out and discard a late body after a newer sign-in. A late `getSessionMe()` does not bind the next account. No product change. Coordinator typecheck passed. `security_client.mjs` passed 37 on the security tree and again on the integrated tree.
- V7: the empty research engine-error fallback `Engine unavailable` now follows the display locale. English text stays the same. The first integrated voice-gate run failed while waiting for `first research answer` in an earlier re-synthesize case. The immediate rerun passed 57. Coordinator typecheck passed. Voice gates passed 57 on the voice tree and again on the integrated rerun. Wake stayed off. Stand-in recognition is not microphone evidence.
- A8: a pairing or restored token that contains whitespace or is longer than 256 characters no longer claims a live session. A 256-character token still pairs. Coordinator Android unit tests: 145 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- W9: a failed reset restore save keeps the previous saved place, display, and free flag, and puts the window back to the pre-reset place. Coordinator cargo rerun: 52 passed, 0 failed, 38 ignored, on the Windows tree and again on the integrated tree. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- S10: owner add, rotate, reauth, and stream calls fail closed after sign-out and discard a late body after a newer sign-in. A late stream result does not become the next sign-in's task. No product change. Coordinator typecheck passed. `security_client.mjs` passed 40 on the security tree and again on the integrated tree.
- U8: remaining settings help, pairing labels, Speech language, and the palette Show floating orb and Hide floating orb labels now follow the display catalog. English labels stay the same, including Pairing key. Coordinator typecheck passed. Session-state passed 22 on the UI tree. The integrated session-state pass came after one first-case 5000 ms timeout. The timeout was not raised. Integrated voice gates passed 57 after the Speech language query was updated for the changed locale. Diamond passed on the rebuilt 8080 client, bundle `index-BAPZ6bXM.js`.
- U9: remaining palette and field labels now follow the display catalog. English labels stay the same, including Skip onboarding and Filter commands. Coordinator typecheck passed. Session-state passed 22 on the UI tree. The integrated session-state pass came after one first-case 5000 ms timeout. The timeout was not raised. Diamond passed on the rebuilt 8080 client, bundle `index-D0DamD-c.js`.
- A9: a stored token that restore would reject no longer reuses the saved conversation id. A valid stored token still restores. Coordinator Android unit tests: 148 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- V8: inspection found no remaining voice-owned user-visible English notice. Phase names stay internal and the in-page heading maps them through the display catalog. No voice product change. Coordinator voice gates passed 57 on the voice tree and again on the integrated tree. Wake stayed off. Stand-in recognition is not microphone evidence.
- W10: a failed expand resize or move restores the previous expanded flag and saved anchor, and puts the window back to the pre-expand size and place. Coordinator cargo rerun: 53 passed, 0 failed, 38 ignored, on the Windows tree and again on the integrated tree. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- S11: `pair()` now rejects an invalid pairing key before ending a live session. `adoptSession()` and `pair()` reject a whitespace or overlong token, and a rejected adoption or pair does not replace a live session. Coordinator typecheck passed. `security_client.mjs` passed 43 on the security tree and again on the integrated tree. `security_native.mjs` passed 5 on the integrated tree.
- U10: remaining header and palette mode labels now follow the display catalog. English labels stay the same, including Refresh and Disconnect. Coordinator typecheck passed. Session-state passed 22 on the UI tree. The integrated session-state pass came after one first-case 5000 ms timeout. The timeout was not raised. Diamond passed on the rebuilt 8080 client, bundle `index-CsWZjf8d.js`.
- A10: a session token with leading or trailing whitespace no longer claims a live session or reuses the saved conversation id. Coordinator Android unit tests: 154 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- V9: inspection found no remaining panel-authored research string that stays English and skips the research copy tables. Engine-supplied text stays as returned. No voice product change. Coordinator voice gates passed 57 on the voice tree and again on the integrated tree. Wake stayed off. Stand-in recognition is not microphone evidence.
- W11: a failed orb show or hide returns that error and keeps the previous saved visibility. Coordinator cargo rerun: 54 passed, 0 failed, 38 ignored, on the Windows tree and again on the integrated tree. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- S12: `pair()` validates the returned engine token before ending a live session. A rejected returned token leaves the previous token, account, conversation, and in-flight request. Coordinator typecheck passed. `security_client.mjs` passed 44 on the security tree and again on the integrated tree. `security_native.mjs` passed 5 on the integrated tree.
- S13: a failed pair request after a live session leaves the previous token, account, and conversation. No product change. Coordinator typecheck passed. `security_client.mjs` passed 45 on the security tree and again on the integrated tree. `security_native.mjs` was not rerun because product code did not change.
- W12: a failed lock hide does not mark the orb lock-hidden, and a failed show after lock keeps `lock_hidden` retryable. Coordinator cargo rerun: 55 passed, 0 failed, 38 ignored, on the Windows tree and again on the integrated tree. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed. The new unit test covers the lock-hidden helpers.
- U11: remaining composer and history labels now follow the display catalog. English labels stay the same, including Hide private previews, Clear history, and Live microphone activity. Coordinator typecheck passed. Session-state passed 22 on the UI tree. The integrated session-state pass came after one first-case 5000 ms timeout. The timeout was not raised. Diamond was not rerun after this package.
- A11: a failed re-pair leaves the previous live session, connection, and stored token. A successful re-pair still replaces the session. Coordinator Android unit tests: 159 tests, 0 failures, 1 skipped, on the worker tree and again on the integrated tree. The 15 second follow wait was not changed. APK was not installed.
- V10: inspection found no user-visible error authored in `local.ts` or `engineSpeech.ts` that stays English after a display-locale change. No voice product change. Coordinator voice gates passed 57 on the voice tree. Integrated voice gates were not rerun after the U11 voice-gate query change. Wake stayed off. Stand-in recognition is not microphone evidence.
- Pause: the user asked to stop for transfer. Product head before the pause commit is `81d18b74b6544d3483adae35c872c85427fe577e`. Resume from `internal/agent-a-pause-checkpoint.md`. Hardware blockers stay recorded and are not re-probed.
- Resume: R1 voice gates 57, R2 diamond after U12, U12 composer and history catalog, W13 restore visibility, A12 rejected stored token clear, V11 speech-failed locale with 58 gates, S14 inspection with security-client 45, U13 onboarding catalog, U14 native orb chrome catalog, W14 failed place-move save, A13 rejected-token session-id coverage. Product head after those packages: `726ba573e87238dc508cdfffc3f28ce4d1391255`.

## Accelerator packages

Completed on `e566dc8`:

- U15/U16/U17: task-card actions, in-page and native orb labels, palette chrome, and App notices. Stop stays available during an in-flight request. Session-state passed 26. Diamond passed, bundle `index-D_Nx33wc.js`.
- A14: Android user-facing controls follow the display catalog. Unit tests: 162 tests, 0 failures, 1 skipped. APK was not installed.
- W15: a failed hidden place restore no longer shows the orb. Cargo: 58 passed, 0 failed, 38 ignored. Native orb window was not observed.
- V12: voice inspection found no remaining voice-owned English that skipped the existing voice catalog. Voice gates passed 58. Wake stayed off.
- S15: security-client passed 45. No product change.

Completed after `e566dc8`:

- A15 `fde08a8`: Android banners and overlay chrome follow the display catalog. Unit tests: 163 tests, 0 failures, 1 skipped.
- U18 `8135a00`: memory, permission, PC-control, and phone-pairing labels. Session-state passed 27.
- W16 `ac288a5`: failed always-on-top restore rolls visibility back. Cargo: 59 passed, 0 failed, 38 ignored.
- U19 `3cb1ab9`: owner-vault and remaining assistant labels. Diamond passed, bundle `index-CU_yeMhi.js`.

## Virtualization recovery

Pause head `88a1f96` was confirmed. Emulator acceleration is still unavailable. Product head `963a84c` shows the R74.02 empty states. Ledger counts are now Agent A 1346 `NOT_RUN`, 32 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. Do not install the APK while no emulator is running.

- U20 `375fd4e`: tray labels and the PC-permission notice follow the display locale. English labels stay the same. Typecheck passed. Session-state passed 32. Security-native passed 5. The native tray was not observed.
- A16 `375fd4e`: a failed security-status fetch returns null instead of an empty dashboard. Android unit tests: 164 tests, 0 failures, 1 skipped. APK was rebuilt and not installed.
- W17 `375fd4e`: a failed drag cancel keeps the start place retryable. Cargo GNU: 61 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- A17 `4b7f010`: a failed memory wipe or Safety toggle keeps the previous state and says the action did not finish. Android unit tests: 166 tests, 0 failures, 1 skipped. APK rebuilt and not installed.
- U21 `4b7f010`: the settings playback sample follows the display locale. English stays the same. Typecheck passed. Session-state passed 32.
- W18 `4b7f010`: a failed startup size does not show the orb. Cargo GNU: 62 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.

## Nested virtualization rebuild pause

Product head `c854c26bc2d1d5d8ddd2b382269887bd9fd5a0d4` holds mode changes until a safe boundary. Session-state passed 31. The ledger was not updated after that commit. Resume from `internal/agent-a-pause-checkpoint.md`. Do not start the packages below until the owner asks.

## Next packages

Continue these after the later accelerator commits. Hardware blockers stay recorded and are not re-probed.

| ID | Module | Product change | Test criterion | Evidence destination |
| --- | --- | --- | --- | --- |
| A16 | Android lifecycle | Inspect the next hardware-independent Android defect after banner mapping. Keep the AT-306 finding. Do not install the APK. | `android\gradlew.bat testDebugUnitTest --rerun-tasks` when the Android SDK is present. Preserve 163 tests, 0 failures, 1 skip unless new coverage replaces that count. | `internal/android-module-checkpoint.md` |
| U20 | UI and accessibility | Inspect remaining user-facing English after the owner-vault catalog, including native tray labels if they can follow display language without a native observation claim. | `npm run typecheck` and `desktop/session_state.mjs` with Edge. Do not raise the 5000 ms timeout. | `internal/ui-module-checkpoint.md` |
| W17 | Windows runtime | Inspect the next hardware-independent native defect after the always-on-top restore guard. Do not claim a native-window observation. | `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` when Cargo and the MSVC linker are present. Keep `live_9` at 100 ms. | `internal/windows-module-checkpoint.md` |
