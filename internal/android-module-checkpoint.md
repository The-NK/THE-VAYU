# Android module checkpoint

Release stays **NOT READY**. This file is the Agent A Android overlay-lifecycle backlog. It does not change historical ledgers, `docs/ax-current.csv`, `docs/parallel/native-ledger.csv`, desktop, backend, or Agent B. No ledger row is marked verified.

- Worker branch: `cursor/android-overlay-lifecycle-be14`
- Worktree: `C:\agent\worktrees\a-android-be14`
- Inspected head: `7a679434b4cb24ef3bbb0f069ca65c0641757ad5`
- Base commit: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
- Package: A1 Android lifecycle
- AT-306 inspection commit: `9bcde3f9df757d88bd2122d8b38ba9876e9dadcf`
- Permission/follow session product commit: `1f61b111f1a672a7a205d27ef0b5fef358936279`
- Routines/memory failed-read product commit: `912bea6153fd0294a847c9259a972bedecfd7bfd`
- Audit/security failed-read product commit: `324f8dccec6f2a820bc1ec9539cea974160186a3`
- Revoked-session action product commit: `6019a1c6fbf828b7e86a127a1d38f403cb7f567f`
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
- AT-306 finding: `MainActivity.onStop()` already ends capture; no overlay Stop-listening action was added
- A failed Safety permission read keeps the last known grant; a 401 during follow signs out without inventing completion
- A failed routines, memory, audit, or security-status read keeps the previously shown state

## Prioritized backlog

| Pri | ID | Contract | Defect / missing behavior | Status |
| --- | --- | --- | --- | --- |
| P0 | A1 | R10.04, R10.05, R32.02, R32.03, AT-048, ADR-004 | Overlay stayed drawn over protected packages. | Fixed in `6d0e012`. Device observation remains open. |
| P0 | A2 | R19.03, R29.09, R139.05 | Session token lived only in memory. | Fixed in `6d0e012`. Pairing code is not stored. |
| P0 | A3 | R29.09 | Conversation `session_id` reset on ViewModel create. | Fixed in `6d0e012`. |
| P0 | A12 | R139.06 | Restore after pair could start a second `follow()` for local task `t1`. | Fixed in `6dd2f47`. One live follow owns a task. |
| P0 | A13 | R138.08, R139.04, AT-306 | AT-306 needs active listening with the main window hidden and a visible stop. Android cancels capture in `MainActivity.onStop()`, and the overlay cannot start listening. | Finding kept. No overlay Stop-listening action was added. Device observation remains open. |
| P0 | A14 | R139.05, R139.01 | A failed `GET /permissions` returned `[]` and `refreshDashboard()` wrote that empty list, turning an existing Safety grant off. A 401 during `follow()` left the UI paired. | Fixed in `1f61b11`. A failed read keeps the last known grant. A later successful read may restore the engine grant. A 401 during follow signs out and does not invent completion. |
| P1 | A15 | R139.05 | A failed `GET /routines` or `GET /memory` returned `[]` and `refreshDashboard()` wrote that empty list, clearing routines or memory already shown. | Fixed in `912bea6`. A failed read keeps the previously loaded list. |
| P1 | A16 | R139.05 | A failed `GET /audit` returned `[]` and a failed `GET /security/status` returned `SecurityDashboardUi()`. `refreshAuditAndSecurity()` wrote those values, clearing audit entries or security status already shown. | Fixed in `324f8dc`. A failed read keeps the previously shown audit entries and security status. A successful empty audit read may still clear the list. |
| P1 | A17 | R35.07, R35.09, R139.05 | On `7a67943`, a 401 during a Safety permission toggle, memory wipe, task check, window choice, undo, plan execute, confirmation, cancel, or audit reverse cleared the repository token and left the UI paired. | Fixed this slice. Those 401s sign out, keep the typed draft, and do not invent completion. |
| P1 | A4 | R10.06, EXEC-176 | Overlay placement ignored density, insets, IME, rotation, and drag. | Fixed in `6d0e012` in code. Drag/rotation still need a device. |
| P1 | A5 | R139.03, R139.04 | Show/Stop used background-unsafe `startService`. | Fixed in `6d0e012`. Device observation remains open. |
| P1 | A6 | R10.02, R139.01 | Overlay grant jumped to system settings with no in-context explanation. | Fixed in `6b29577`. Dialog appearance needs a device. |
| P1 | A7 | R139.06 | Prolonged `follow()` disconnect was unlabeled. | Fixed in `6b29577`. The later duplicate-follow regression is A12. |
| P1 | A11 | R45.05, R139.05 | After session restore, in-flight task cards were not re-fetched. | Fixed in `6b29577` when `GET /tasks` is reachable. Failed list retry and follow ownership remain integrated. |
| P2 | A8 | R139.05 | Pairing VIEW intent after process death. | Fixed in `6d0e012` for the unpaired case. |
| P2 | A9 | R10.03 | Overlay had Stop, not a separate Hide that keeps the service. | Fixed in `63430fe`. Device observation remains open. |
| P2 | A10 | R10.09, R32.07, R139.09, AT-046..049, AT-156 | Device/emulator overlay traces are unobserved. | Blocked: no usable Android virtualization on this VM |

## A1 inspection on `7a67943`

Worktree was already clean at `7a679434b4cb24ef3bbb0f069ca65c0641757ad5`. No reset was required.

### Pairing and reconnect

- Pairing still requires an explicit confirm for a `vayu://pair` link. Extra fields, public addresses, and a missing fingerprint are rejected in `EngineEndpoint.parse`.
- The pairing code and pairing key are not written to `EncryptedMemoryStore`. Persistable keys remain engine link, session token, and session id.
- `allowBackup` is false. A restored token reconnects without pairing again. A later 401 on dashboard refresh still signs out and clears the stored token.
- Pairing challenge results still map consumed, expired, wrong-account, upgrade, untrusted, and unreachable separately.

No pairing or reconnect product change.

### Permission revocation state

- Overlay revoke still stops the service through `stopIfRevoked`, the AppOps watch, and the 1s poll. Safety overlay re-check still runs on resume.
- OS microphone loss on resume still calls `onMicrophoneAccessLost()` and keeps typed input.
- A failed `GET /permissions` still keeps the last known Safety grant.
- Genuine defect: a 401 during `togglePermission()` cleared the repository token, returned false, and left `uiState.paired` true. The same unpaired-after-401 gap remained on memory wipe, task check, window choice, undo, plan execute, confirmation, cancel, and audit reverse. Follow, dashboard restore, and command submit already signed out.

Repair: after those actions, `CommandViewModel` signs out through `dropExpiredSession()` when the repository is no longer paired. A 401 does not invent a completed task. A non-401 failure still leaves the session paired.

### Secure storage and configuration recovery

- `EncryptedMemoryStore` writes only the reconnect keys allowed by `SecureStoragePolicy`.
- `CommandViewModel` is activity-scoped, so a configuration change keeps the live session, draft, and task cards. Overlay placement reclamps in `VayuFloatingOrbService.onConfigurationChanged`.
- Process-death restore still reloads the encrypted token and session id, then refreshes the dashboard.

No storage or configuration product change.

### Failed reads that still clear shown state

Dashboard reads already use nullable results: permissions, routines, memory, audit, and security status. A failed read keeps the previously shown value. A successful empty audit read may still clear entries. `GET /tasks` restore still treats a failed list as null and does not invent completion. Follow still keeps the last known task card across a disconnect.

No remaining failed-read clear was found on this head.

### Notification privacy

- The overlay foreground notification uses `Notification.VISIBILITY_PRIVATE` on the channel and `NotificationCompat.VISIBILITY_PRIVATE` on the notification.
- Title and text name the assistant and the Hide/Stop actions. They do not include a pairing code, session token, transcript, or task contents.

No notification product change. Lock-screen observation stays blocked without a device.

## AT-306 inspection kept

No product change for listening. Capture still cannot survive a hidden main window.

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

Decision: do not add a notification action that stops listening. Listening cannot start while `MainActivity` is not visible, and any capture that began in the main window is cancelled as soon as that window hides. AT-306 still needs listening that survives a hidden main window plus a visible stop. R138.08 / R139.04 overlay stop-during-listening remains unmet for that reason. AT-306 was not marked verified. Device microphone evidence was not collected. Device evidence stays blocked.

Files inspected this slice: `MainActivity.kt`, `CommandViewModel.kt`, `VayuRepository.kt`, `EncryptedMemoryStore.kt`, `SecureStoragePolicy.kt`, `SessionVault.kt`, `EngineEndpoint.kt`, `PairingRestorePolicy.kt`, `ClientPermissionPolicy.kt`, `ClientRecovery.kt`, `VayuFloatingOrbService.kt`, `VayuSubScreens.kt`, `CommandScreen.kt`, `PairingScreen.kt`, `VoiceInputManager.kt`, `AndroidManifest.xml`.

## Tests

Command: `android\gradlew.bat testDebugUnitTest --offline --rerun-tasks` in `C:\agent\worktrees\a-android-be14`

- Result after this slice: **92 tests, 0 failures, 1 skipped** (`EnginePairingTest.liveEngine` without `VAYU_LIVE_LINK`)
- Existing 90 tests preserved, including the expected liveEngine skip
- The existing 15 second follow-disconnect wait was not changed. `prolongedFollowDisconnectIsLabeledAndLaterUsesTheEngineResult` passed
- New coverage this slice: a 401 during a Safety permission toggle signs out; a 401 during a task check signs out. Neither path invents `COMPLETED`
- AT-306 finding kept. No overlay Stop-listening action was added. Restore retry, follow ownership, Safety-read repair, and failed-read repairs were not redone.

Debug APK was not rebuilt this pass and was not installed. Emulator, KVM, and device were not re-probed.

## Remaining defects and blockers

- Overlay hide on protected apps still depends on the scoped accessibility service.
- Device/emulator evidence for overlay grant dialog, Hide, Show, drag, rotation, revoke, lock screen, notification privacy, background Stop, and AT-306 microphone Stop is blocked. The APK was not installed. Emulator/KVM was not re-probed. Device observation stays blocked.
- Parallel verification rows were not marked verified.

## Resume

Stay on `cursor/android-overlay-lifecycle-be14` in `C:\agent\worktrees\a-android-be14`. Do not rewrite earlier commits. Do not push unless asked. Keep the AT-306 finding: capture still ends in `MainActivity.onStop()`. Hardware-independent A1 repair on `7a67943` is the revoked-session sign-out after Safety and task actions. Remaining work is device observation (A10) and any later decision to keep listening after the main window hides. Device validation waits on an authorized Android runtime. Release stays **NOT READY**.
