# Android module checkpoint

Release stays **NOT READY**. This file is the Agent A Android overlay-lifecycle backlog. It does not change historical ledgers, `docs/ax-current.csv`, desktop, backend, or Agent B.

- Worker branch: `cursor/android-overlay-lifecycle-be14`
- Worktree: `C:\agent\worktrees\a-android-be14`
- Base commit: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
- Reset onto: `5f1245a462b1083eedc16fc39dc54fc7745e8c94`
- Restore-retry commit: `8865b284702b461dc657b71d5dc9796eb9cc4490` (rejected by coordinator independent rerun)
- Follow-ownership product commit: `6dd2f47b9bfa2ada0c71e2f5db325f18e506dcae`
- A9 product commit: `63430fe3e062e0c7ca53ac91071fa8b3fd3b4059`
- Ownership: `android/**` plus this checkpoint
- Contract focus: R10, R32.02, R139, plus pairing/reconnect R19.03, R29.09, R35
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

## Prioritized backlog

| Pri | ID | Contract | Defect / missing behavior | Status |
| --- | --- | --- | --- | --- |
| P0 | A1 | R10.04, R10.05, R32.02, R32.03, AT-048, ADR-004 | Overlay stayed drawn over protected packages. | Fixed in `6d0e012`. Device observation remains open. |
| P0 | A2 | R19.03, R29.09, R139.05 | Session token lived only in memory. | Fixed in `6d0e012`. Pairing code is not stored. |
| P0 | A3 | R29.09 | Conversation `session_id` reset on ViewModel create. | Fixed in `6d0e012`. |
| P0 | A12 | R139.06 | Restore after pair could start a second `follow()` for local task `t1`. The extra reader could consume `/tasks/t1` after the miss window and clear the disconnect banner. | Fixed in `6dd2f47`. One live follow owns a task. Restored in-flight work still follows. |
| P1 | A4 | R10.06, EXEC-176 | Overlay placement ignored density, insets, IME, rotation, and drag. | Fixed in `6d0e012` in code. Drag/rotation still need a device. |
| P1 | A5 | R139.03, R139.04 | Show/Stop used background-unsafe `startService`. | Fixed in `6d0e012`. Device observation remains open. |
| P1 | A6 | R10.02, R139.01 | Overlay grant jumped to system settings with no in-context explanation. | Fixed in `6b29577`. Dialog appearance needs a device. |
| P1 | A7 | R139.06 | Prolonged `follow()` disconnect was unlabeled. | Fixed in `6b29577`. The later duplicate-follow regression is A12. |
| P1 | A11 | R45.05, R139.05 | After session restore, in-flight task cards were not re-fetched. | Fixed in `6b29577` when `GET /tasks` is reachable. Failed list retry is in `8865b28`. Restore must not start a second follow for a task already being followed (`6dd2f47`). |
| P2 | A8 | R139.05 | Pairing VIEW intent after process death. | Fixed in `6d0e012` for the unpaired case. |
| P2 | A9 | R10.03 | Overlay had Stop, not a separate Hide that keeps the service. | Fixed in `63430fe`. Hide removes the window and keeps the foreground service. Stop still ends it. Device observation remains open. |
| P2 | A10 | R10.09, R32.07, R139.09, AT-046..049, AT-156 | Device/emulator overlay traces are unobserved. | Blocked: no usable Android virtualization on this VM |

## Observed failure before `6dd2f47`

Coordinator independent rerun of `8865b28` was not accepted. This worker then reproduced the same isolated failure on `C:\agent\worktrees\a-android-be14`:

- Command: `.\gradlew.bat testDebugUnitTest --offline --tests com.vayu.agent.FollowAndTaskRestoreTest.prolongedFollowDisconnectIsLabeledAndLaterUsesTheEngineResult --rerun-tasks`
- Result: `1 test completed, 1 failed`
- Failure: `kotlinx.coroutines.TimeoutCancellationException: Timed out waiting for 15000 ms` at `FollowAndTaskRestoreTest.kt:92` in `prolongedFollowDisconnectIsLabeledAndLaterUsesTheEngineResult`
- The disconnect waits and assertions were left unchanged. The 15s timeout was not lengthened.

Cause verified after that rerun: `pair()` sets `paired` and calls `refreshDashboard()`. Restore then calls `applyRestoredTasks()`. The disconnect dispatcher returns `[]` for `GET /tasks`. If the command already placed local task `t1` in `recentTasks`, restore kept that executing task and launched another `follow()`. The second follow could read `/tasks/t1` after the miss window, clear the disconnect banner, and the existing 15s wait never observed it.

## Tests

Command: `android\gradlew.bat testDebugUnitTest --offline --rerun-tasks` in `C:\agent\worktrees\a-android-be14`

- Result after `6dd2f47`: **84 tests, 0 failures, 1 skipped** (`EnginePairingTest.liveEngine` without `VAYU_LIVE_LINK`)
- `prolongedFollowDisconnectIsLabeledAndLaterUsesTheEngineResult` passed in that full rerun
- Existing 80-test suite preserved, including the expected liveEngine skip
- Restore-retry coverage from `8865b28` remains: first `GET /tasks` failure then a later retry restores the in-flight task; a stale retry after sign-out does not apply; an unreachable list still does not invent completion
- New coverage this slice: restore does not start a second follow for a task already being followed

Debug APK was not rebuilt this pass and was not installed. Emulator, KVM, and device were not re-probed.

## Remaining defects and blockers

- Overlay hide on protected apps still depends on the scoped accessibility service.
- Device/emulator evidence for overlay grant dialog, Hide, Show, drag, rotation, revoke, lock screen, and background Stop is blocked. The APK was not installed. Emulator/KVM was not re-probed. Device observation stays blocked.
- Parallel verification rows were not marked verified.

## Resume

Stay on `cursor/android-overlay-lifecycle-be14` in `C:\agent\worktrees\a-android-be14`. Do not rewrite earlier commits. Do not push unless asked. Hardware-independent follow ownership is in `6dd2f47`. Remaining work is device observation (A10). Device validation of overlay Hide, Show, Stop, grant, drag, revoke, follow disconnect, and restored task cards waits on an authorized Android runtime.
