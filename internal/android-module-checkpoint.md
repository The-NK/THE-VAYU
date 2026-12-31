# Android module checkpoint

Release stays **NOT READY**. This file is the Agent A Android overlay-lifecycle backlog. It does not change historical ledgers, `docs/ax-current.csv`, desktop, backend, or Agent B.

- Worker branch: `cursor/android-overlay-lifecycle-be14`
- Worktree: `C:\agent\worktrees\a-android-be14`
- Base commit: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
- Reset onto: `6be924fdbd330987e616842808b9b04af9763725`
- Follow-ownership product commit: `6dd2f47b9bfa2ada0c71e2f5db325f18e506dcae`
- A9 product commit: `63430fe3e062e0c7ca53ac91071fa8b3fd3b4059`
- Ownership: `android/**` plus this checkpoint
- Contract focus: R10, R32.02, R138.08, R139, AT-306, plus pairing/reconnect R19.03, R29.09, R35
- Push: not performed

## Already preserved (do not redo)

- Overlay revocation stops the floating service (`OverlayPermissionPolicy`, AppOps watch, 1s poll, `stopIfRevoked`)
- Late voice callback isolation (`VoiceCaptureGate`, `VoiceDraftSession`)
- Lost-reply idempotency key reuse
- Pairing session isolation (late replies cannot end or replace the next session)
- Overlay and microphone denials keep typed input available
- Pairing links with extra fields or public addresses are rejected
- Protected-app overlay hide, encrypted session restore, overlay clamp/drag math, foreground start / `stopService`
- Overlay-grant explanation, follow-disconnect labeling, in-flight task restore from `GET /tasks`
- Overlay Hide that keeps the foreground service; Stop still ends it
- Bounded `GET /tasks` restore retry while the same session stays live; a failed list does not invent completion
- One live follow owns a task; restore does not start a second follow for a task already being followed

## Prioritized backlog

| Pri | ID | Contract | Defect / missing behavior | Status |
| --- | --- | --- | --- | --- |
| P0 | A1 | R10.04, R10.05, R32.02, R32.03, AT-048, ADR-004 | Overlay stayed drawn over protected packages. | Fixed in `6d0e012`. Device observation remains open. |
| P0 | A2 | R19.03, R29.09, R139.05 | Session token lived only in memory. | Fixed in `6d0e012`. Pairing code is not stored. |
| P0 | A3 | R29.09 | Conversation `session_id` reset on ViewModel create. | Fixed in `6d0e012`. |
| P0 | A12 | R139.06 | Restore after pair could start a second `follow()` for local task `t1`. | Fixed in `6dd2f47`. One live follow owns a task. |
| P0 | A13 | R138.08, R139.04, AT-306 | AT-306 needs active listening with the main window hidden and a visible stop. Android cancels capture in `MainActivity.onStop()`, and the overlay cannot start listening. | Finding recorded this slice. No overlay Stop-listening action was added. Device observation remains open. |
| P1 | A4 | R10.06, EXEC-176 | Overlay placement ignored density, insets, IME, rotation, and drag. | Fixed in `6d0e012` in code. Drag/rotation still need a device. |
| P1 | A5 | R139.03, R139.04 | Show/Stop used background-unsafe `startService`. | Fixed in `6d0e012`. Device observation remains open. |
| P1 | A6 | R10.02, R139.01 | Overlay grant jumped to system settings with no in-context explanation. | Fixed in `6b29577`. Dialog appearance needs a device. |
| P1 | A7 | R139.06 | Prolonged `follow()` disconnect was unlabeled. | Fixed in `6b29577`. The later duplicate-follow regression is A12. |
| P1 | A11 | R45.05, R139.05 | After session restore, in-flight task cards were not re-fetched. | Fixed in `6b29577` when `GET /tasks` is reachable. Failed list retry and follow ownership are already integrated on `6be924f`. |
| P2 | A8 | R139.05 | Pairing VIEW intent after process death. | Fixed in `6d0e012` for the unpaired case. |
| P2 | A9 | R10.03 | Overlay had Stop, not a separate Hide that keeps the service. | Fixed in `63430fe`. Device observation remains open. |
| P2 | A10 | R10.09, R32.07, R139.09, AT-046..049, AT-156 | Device/emulator overlay traces are unobserved. | Blocked: no usable Android virtualization on this VM |

## AT-306 inspection on `6be924f`

No product change. The overlay and its notification do not stop capture. Capture already ends when the main window hides, so the AT-306 given state cannot occur.

Code path that starts listening, while the main window is visible:

1. `CommandScreen` in-app orb click calls `CommandViewModel.stopVoice()` if already listening, otherwise `requestVoiceCapture()`.
2. After OS microphone grant, `onOsMicrophonePermission(true)` calls `startVoiceCapture()`.
3. `startVoiceCapture()` calls `VoiceInputManager.startListening(...)`.

Code path that ends capture when the main window hides:

1. `MainActivity.onStop()` calls `viewModel.stopVoice()`.
2. `CommandViewModel.stopVoice()` cancels `VoiceDraftSession`, clears `liveVoiceToken`, and calls `VoiceInputManager.cancel()`.
3. `VoiceInputManager.cancel()` increments `VoiceCaptureGate`, calls `SpeechRecognizer.cancel()`, and resets `VoiceUiState`.

Overlay and notification paths that do **not** stop capture:

- Overlay tap in `VayuFloatingOrbService` (`ACTION_UP` without drag) only starts `MainActivity`. It does not call `startListening` or `stopVoice`.
- Notification Hide / Show / Stop send `ACTION_HIDE`, `ACTION_SHOW`, or `ACTION_STOP` to `VayuFloatingOrbService`. `ACTION_STOP` calls `stopBecauseRevoked()`, which removes the overlay window and `stopSelf()`. It does not call `stopVoice()`.
- Overlay permission revocation still stops the service through `stopIfRevoked` / AppOps / the 1s poll. That path was left unchanged.

Decision: do not add a notification action that stops listening. Listening cannot start while `MainActivity` is not visible, and any capture that began in the main window is cancelled as soon as that window hides. AT-306 still needs listening that survives a hidden main window plus a visible stop. The current missing behavior is that capture is cancelled as soon as the main window hides, so the overlay is not a listening surface. R138.08 / R139.04 overlay stop-during-listening remains unmet for that reason. AT-306 was not marked verified. Device microphone evidence was not collected.

Files inspected: `MainActivity.kt`, `CommandScreen.kt`, `CommandViewModel.kt`, `VoiceInputManager.kt`, `VoiceCaptureGate.kt`, `VayuFloatingOrbService.kt`, `VayuSubScreens.kt`, `AndroidManifest.xml`.

## Tests

Command: `android\gradlew.bat testDebugUnitTest --offline --rerun-tasks` in `C:\agent\worktrees\a-android-be14`

- Result on `6be924f` this slice: **84 tests, 0 failures, 1 skipped** (`EnginePairingTest.liveEngine` without `VAYU_LIVE_LINK`)
- No tests were added. Existing waits were not changed.
- Coordinator rerun of the integrated tree was already 84 tests, 0 failures, 1 skipped. Restore retry and follow ownership were not redone.

Debug APK was not rebuilt this pass and was not installed. Emulator, KVM, and device were not re-probed.

## Remaining defects and blockers

- Overlay hide on protected apps still depends on the scoped accessibility service.
- Device/emulator evidence for overlay grant dialog, Hide, Show, drag, rotation, revoke, lock screen, background Stop, and AT-306 microphone Stop is blocked. The APK was not installed. Emulator/KVM was not re-probed. Device observation stays blocked.
- Parallel verification rows were not marked verified.

## Resume

Stay on `cursor/android-overlay-lifecycle-be14` in `C:\agent\worktrees\a-android-be14`. Do not rewrite earlier commits. Do not push unless asked. AT-306 inspection found that `MainActivity.onStop()` already ends capture, so no overlay Stop-listening action was added. Remaining work is device observation (A10) and any later decision to keep listening after the main window hides. Device validation waits on an authorized Android runtime.
