# Android module checkpoint

Release stays **NOT READY**. This file is the Agent A Android overlay-lifecycle backlog. It does not change historical ledgers, `docs/ax-current.csv`, `docs/parallel/native-ledger.csv`, desktop, backend, or Agent B. No ledger row is marked verified.

- Worker branch: `cursor/android-overlay-lifecycle-be14`
- Worktree: `C:\agent\worktrees\a-android-be14`
- Inspected head: `7f9e2caf21647c924b1e946066fb3740597125ec`
- Base commit: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
- Package: A5 Android lifecycle
- AT-306 inspection commit: `9bcde3f9df757d88bd2122d8b38ba9876e9dadcf`
- Permission/follow session product commit: `1f61b111f1a672a7a205d27ef0b5fef358936279`
- Routines/memory failed-read product commit: `912bea6153fd0294a847c9259a972bedecfd7bfd`
- Audit/security failed-read product commit: `324f8dccec6f2a820bc1ec9539cea974160186a3`
- A1 revoked-session action product commit: `ff73317` (integrated from worker `6019a1c`)
- A2 confirmation/plan failed-reply product commit: `bd58de9` (integrated from worker `982f835`)
- A3 lost-command stub product commit: `35ec8c59f5a8b2860b98a4bb1a49a416dd51e328`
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
- A 401 during a Safety toggle, memory wipe, task check, window choice, undo, plan execute, confirmation, cancel, or audit reverse signs out
- A failed confirmation or plan reply keeps the shown card and does not invent completion
- A lost `/commands` reply stays an honest unverified stub; a later successful retry drops that stub
- An unreadable cancel, undo, window choice, or verify reply keeps the shown card and does not invent completion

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
| P1 | A17 | R35.07, R35.09, R139.05 | A 401 during a Safety permission toggle, memory wipe, task check, window choice, undo, plan execute, confirmation, cancel, or audit reverse cleared the repository token and left the UI paired. | Fixed in A1 (`ff73317`). Those 401s sign out, keep the typed draft, and do not invent completion. |
| P1 | A18 | R139.05 | A failed confirmation or plan-execute reply replaced the shown card with a blank `UNCERTAIN` stub, clearing the summary, user input, and confirmation prompt already shown. | Fixed in `bd58de9`. The shown card stays, marked unverified so the PC can be checked. A failed reply does not invent completion. |
| P1 | A19 | R139.05 | On `cd96abe`, a lost `/commands` reply built an `offline_` `UNCERTAIN` stub. That stub did not clear a previously shown card and did not invent completion. A later successful retry of the same command left the invented stub beside the engine result. | Failed-reply stub kept as the honest unverified result. Fixed in `35ec8c5`: retry now drops the stub for that command. |
| P1 | A20 | R139.05 | On `72b8ee6`, a 200 cancel, undo, window choice, or verify body with no `task_id` or `status` was parsed as a failed task with an empty id. `update()` then prepended that invented card. | Integrated before A5. Those replies now require HTTP success plus a task id and status. |
| P1 | A21 | R139.05 | On `7f9e2ca`, `submitCommand`, `fetchTask`, `fetchTasks`, `resolveConfirmation`, and `executePlan` still called `parseTaskSession()` directly. A 200 body with no task id became a failed card with an empty id. A command body with `status: completed` and no task id invented completion instead of the `offline_` stub. Confirmation and plan execute replaced the shown card and cleared its task id. A follow read with `task_id` and no status replaced the executing card with failed. A restore list of `[{}]` or a completed item with no id invented a restored card. | Fixed in this slice. Those paths now require a named task id and status. An unreadable command stays the `offline_` `UNCERTAIN` stub. A 401 still signs out. |
| P1 | A4 | R10.06, EXEC-176 | Overlay placement ignored density, insets, IME, rotation, and drag. | Fixed in `6d0e012` in code. Drag/rotation still need a device. |
| P1 | A5 | R139.03, R139.04 | Show/Stop used background-unsafe `startService`. | Fixed in `6d0e012`. Device observation remains open. |
| P1 | A6 | R10.02, R139.01 | Overlay grant jumped to system settings with no in-context explanation. | Fixed in `6b29577`. Dialog appearance needs a device. |
| P1 | A7 | R139.06 | Prolonged `follow()` disconnect was unlabeled. | Fixed in `6b29577`. The later duplicate-follow regression is A12. |
| P1 | A11 | R45.05, R139.05 | After session restore, in-flight task cards were not re-fetched. | Fixed in `6b29577` when `GET /tasks` is reachable. Failed list retry and follow ownership remain integrated. |
| P2 | A8 | R139.05 | Pairing VIEW intent after process death. | Fixed in `6d0e012` for the unpaired case. |
| P2 | A9 | R10.03 | Overlay had Stop, not a separate Hide that keeps the service. | Fixed in `63430fe`. Device observation remains open. |
| P2 | A10 | R10.09, R32.07, R139.09, AT-046..049, AT-156 | Device/emulator overlay traces are unobserved. | Blocked: no usable Android virtualization on this VM |

## A5 inspection on `7f9e2ca`

Worktree was already clean at `7f9e2caf21647c924b1e946066fb3740597125ec`. No further reset was required.

### Remaining direct parse paths

On this head, cancel, undo, window choice, and verify already used `parseActionTask()`. `submitCommand()`, `fetchTask()`, `fetchTasks()`, `resolveConfirmation()`, and `executePlan()` still called `parseTaskSession()` directly. That parser still defaults a missing `status` to failed and a missing `task_id` to `""`.

A disconnect on `/commands` already became the `offline_` `UNCERTAIN` stub. A 401 on `/commands` with body `{}` still signed out.

A follow read of `GET /tasks/t1` with body `{}` did not rewrite the shown `t1` card, because `replaceTask()` matches by task id and the parsed empty id matched nothing. That unreadable read was still treated as a parsed failed task, so follow stopped.

### Genuine unreadable-success defect

Inspection tests on the unrepaired tree failed in these cases:

- A 200 `/commands` body of `{}` did not stay the `offline_` stub.
- A 200 `/commands` body `{"status":"completed","summary":"Opened Notepad."}` invented completion and cleared the typed draft.
- A 200 confirmation or plan-execute body of `{}` replaced the shown `t1` card and cleared its task id, summary, and prompt.
- A 200 confirmation body with `status: completed` and no task id invented completion on the shown card.
- A follow read `{"task_id":"t1"}` with no status replaced the executing card with failed and wiped the shown summary.
- Restore of `[{}]` invented a failed card with an empty id. Restore of a completed list item with no id invented completion.

Repair: those five paths now use the same readable-task check. A reply is accepted only when HTTP succeeded and the body has a non-empty `task_id` and `status`. An unreadable command falls through to the existing `offline_` `UNCERTAIN` stub and keeps the typed draft. An unreadable confirmation or plan reply returns null, so the shown card stays marked unverified. An unreadable follow read returns null, so the shown executing card stays. An unreadable task list returns null, so restore retries and does not invent a card. A 401 still drops the token in the interceptor and signs out.

## AT-306 inspection kept

No product change for listening. Capture still cannot survive a hidden main window.

1. `CommandScreen` in-app orb click calls `CommandViewModel.stopVoice()` if already listening, otherwise `requestVoiceCapture()`.
2. After OS microphone grant, `onOsMicrophonePermission(true)` calls `startVoiceCapture()`.
3. `startVoiceCapture()` calls `VoiceInputManager.startListening(...)`.
4. `MainActivity.onStop()` calls `viewModel.stopVoice()`.
5. Overlay tap only starts `MainActivity`. Notification Stop ends the overlay service and does not call `stopVoice()`.

Decision: do not add a notification action that stops listening. Listening cannot start while `MainActivity` is not visible, and any capture that began in the main window is cancelled as soon as that window hides. AT-306 was not marked verified. Device microphone evidence was not collected. Device evidence stays blocked.

Files inspected this slice: `VayuRepository.kt`, `CommandViewModel.kt`, `ClientRecovery.kt`, `MainActivity.kt`, `CommandClientRecoveryTest.kt`, `SessionRestoreTest.kt`, `FollowAndTaskRestoreTest.kt`.

## Tests

Command: `android\gradlew.bat testDebugUnitTest --offline --rerun-tasks` in `C:\agent\worktrees\a-android-be14`

- Result after this slice: **129 tests, 0 failures, 1 skipped** (`EnginePairingTest.liveEngine` without `VAYU_LIVE_LINK`)
- Existing 119 tests preserved, including the expected liveEngine skip
- The existing 15 second follow-disconnect wait was not changed. `prolongedFollowDisconnectIsLabeledAndLaterUsesTheEngineResult` passed
- New coverage this slice: unreadable and completed-without-id command replies stay the unverified stub; a 401 unreadable command still signs out; unreadable confirmation and plan execute keep the shown card; a completed confirmation body with no task id does not invent completion; unreadable follow reads keep the executing card; unreadable restore lists do not invent a card
- AT-306 finding kept. No overlay Stop-listening action was added.

Debug APK was not rebuilt this pass and was not installed. Emulator, KVM, and device were not re-probed.

## Remaining defects and blockers

- Overlay hide on protected apps still depends on the scoped accessibility service.
- Device/emulator evidence for overlay grant dialog, Hide, Show, drag, rotation, revoke, lock screen, notification privacy, background Stop, and AT-306 microphone Stop is blocked. The APK was not installed. Emulator/KVM was not re-probed. Device observation stays blocked.
- Parallel verification rows were not marked verified.

## Resume

Stay on `cursor/android-overlay-lifecycle-be14` in `C:\agent\worktrees\a-android-be14`. Do not rewrite earlier commits. Do not push unless asked. Keep the AT-306 finding: capture still ends in `MainActivity.onStop()`. Hardware-independent A5 repair on `7f9e2ca` rejects an unreadable command, confirmation, plan execute, task read, or task list so shown work stays and a lost command remains the unverified stub. Remaining work is device observation (A10) and any later decision to keep listening after the main window hides. Device validation waits on an authorized Android runtime. Release stays **NOT READY**.
