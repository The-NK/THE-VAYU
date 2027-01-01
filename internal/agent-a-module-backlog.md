# Agent A module backlog

Base: `0d4115d51b8c6ddfb092f4f061d6ae1c899c0833`. PR #10. Release stays **NOT READY**. Central AX ledger, historical ledgers, and `docs/parallel/native-ledger.csv` stay unchanged. No row is marked verified by this backlog.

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

The 1370 Agent A `NOT_RUN` rows stay `NOT_RUN`. Hardware-independent product work continues against `docs/contract.txt` without rewriting those rows.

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

Agent B head is now `4327e26c9bd1745c880fe9c0f566b87dfe63147e`. On that head, a live query stores a `running` record before provider work, and `cancel()` still requires that stored record. `/research/query` still returns the research id only when the request finishes, and the desktop client has no in-flight id to cancel. This branch's own engine still stores the record when the query returns. Agent A does not edit Agent B. Client abort and late-result ignore stay in place until B exposes the in-flight id.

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
- Next packages: U7 remaining settings headings and actions; A7 blank pairing token; V6 research helper errors; W7 failed settle and restore saves; S8 remaining task and pairing client calls. Hardware blockers stay recorded and are not re-probed.

## Next packages

| ID | Module | Product change | Test criterion | Evidence destination |
| --- | --- | --- | --- | --- |
| U7 | UI and accessibility | Move the remaining SettingsCenter headings and actions that stay English into the display catalog: Opt out of optional telemetry, Keep unsent draft on error, Active provider, Measured latency, Paired devices, Capability inventory, Hide code, Export personal data, Clear session history, and Wipe memory. English labels stay the same. Update session-state and diamond if an accessible name they query changes. | `npm run typecheck` and `desktop/session_state.mjs` with Edge. Do not raise the 5000 ms timeout. Diamond runs after the coordinator rebuilds the 8080 client. | `internal/ui-module-checkpoint.md` |
| A7 | Android lifecycle | Fix a remaining hardware-independent defect where `pair()` stores a blank session token and `paired()` then reports a live session. A pairing reply with a missing or blank token must not claim paired. A 401 or rejected pairing must stay unpaired. Keep the AT-306 finding. Do not install the APK. | `android\gradlew.bat testDebugUnitTest --offline --rerun-tasks`. Preserve 133 tests, 0 failures, 1 skip unless new coverage replaces that count. Do not change the 15 second follow wait. | `internal/android-module-checkpoint.md` |
| V6 | Voice control | Localize the ResearchPanel helper errors that stay English after the display locale changes: the sensitive-input, origin, and session-limit notices, Pair again, Update Vayu, and HTTPS required. English strings stay the same if a current test queries them. Keep secret redaction. Do not post `/research/{id}/cancel` without an in-flight id. Do not edit `App.tsx`, `SettingsCenter.tsx`, or Agent B. Do not enable wake. | `node desktop/voice_gates.mjs` with Edge. Wake stays off. | `internal/voice-module-checkpoint.md` |
| W7 | Windows runtime | Fix a hardware-independent defect where `settle` or `restore_place` moves the orb window and then ignores a failed settings save, leaving the window away from the last saved place. On a failed save, put the window back to the position it had before that move. Do not claim a native-window observation. | `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop`. Add coverage if the save-failure path can be tested without a live window. Run the live suite only if typing, click, Undo, or Stop behavior changes. Keep `live_9` at 100 ms. | `internal/windows-module-checkpoint.md` |
| S8 | Security and permissions | Add client coverage that `confirmTask()`, `editTaskPlan()`, `executePlan()`, `cancelTask()`, `verifyTask()`, `undoTask()`, `createChallenge()`, `getPairingLink()`, `listModels()`, `ownerCredentialImpact()`, and `ownerTestCredential()` fail closed after sign-out and discard a late body after a newer sign-in. Change product code only if a new case fails. Do not weaken the permission policy. | `npm run typecheck` and `node desktop/security_client.mjs`. The new cases must pass. Run `desktop/security_native.mjs` only if product code changes and port 5173 is free. | `internal/security-module-checkpoint.md` |
