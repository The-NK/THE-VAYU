# Android module checkpoint

Release stays **NOT READY**. This file is the Agent A Android overlay-lifecycle backlog. It does not change historical ledgers, `docs/ax-current.csv`, desktop, backend, or Agent B.

- Worker branch: `cursor/android-overlay-lifecycle-be14`
- Worktree: `C:\agent\worktrees\a-android-be14`
- Base commit: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
- First product commit: `6d0e012d71b8fb13b8e53dcc951326006a303308` (not rewritten)
- First checkpoint commit: `3ba4c4e2df91c98721c0d993d32f9f3bb6964186` (not rewritten)
- Second product commit: `6b29577914395adee6b671dc6e9a6bca866ee697`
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

## Prioritized backlog

| Pri | ID | Contract | Defect / missing behavior | Status |
| --- | --- | --- | --- | --- |
| P0 | A1 | R10.04, R10.05, R32.02, R32.03, AT-048, ADR-004 | Overlay stayed drawn over protected packages. | Fixed in `6d0e012`. Device observation remains open. |
| P0 | A2 | R19.03, R29.09, R139.05 | Session token lived only in memory. | Fixed in `6d0e012`. Pairing code is not stored. |
| P0 | A3 | R29.09 | Conversation `session_id` reset on ViewModel create. | Fixed in `6d0e012`. |
| P1 | A4 | R10.06, EXEC-176 | Overlay placement ignored density, insets, IME, rotation, and drag. | Fixed in `6d0e012` in code. Drag/rotation still need a device. |
| P1 | A5 | R139.03, R139.04 | Show/Stop used background-unsafe `startService`. | Fixed in `6d0e012`. Device observation remains open. |
| P1 | A6 | R10.02, R139.01 | Overlay grant jumped to system settings with no in-context explanation. | Fixed in `6b29577`. Dialog copy/policy unit-tested. Dialog appearance needs a device. |
| P1 | A7 | R139.06 | Prolonged `follow()` disconnect was unlabeled. | Fixed in `6b29577`. After 3 missed fetches the last known state stays and the banner says nothing was marked complete. Later engine reads still win. |
| P1 | A11 | R45.05, R139.05 | After session restore, in-flight task cards were not re-fetched. | Fixed in `6b29577` when `GET /tasks` is reachable. Unreachable lists leave the feed empty and do not invent completion. |
| P2 | A8 | R139.05 | Pairing VIEW intent after process death. | Fixed in `6d0e012` for the unpaired case. |
| P2 | A9 | R10.03 | Overlay has Stop, not a separate Hide that keeps the service. | Open, low |
| P2 | A10 | R10.09, R32.07, R139.09, AT-046..049, AT-156 | Device/emulator overlay traces are unobserved. | Blocked: no usable Android virtualization on this VM |

## Tests

Command: `android\gradlew.bat testDebugUnitTest` in `C:\agent\worktrees\a-android-be14`

- Result after `6b29577`: **76 tests, 0 failures, 1 skipped** (`EnginePairingTest.liveEngine` without `VAYU_LIVE_LINK`)
- Previous slice: 71 tests, 0 failures, 1 skipped
- Original suite preserved: 54 tests including the expected liveEngine skip
- New coverage this slice: overlay-grant explanation policy, follow-disconnect labeling, MockWebServer follow reconnect, session-restore task reload, unreachable list does not invent completion

Debug APK from the first slice was not rebuilt this pass and was not installed.

## Remaining defects and blockers

- Overlay hide on protected apps still depends on the scoped accessibility service.
- Device/emulator evidence for overlay grant dialog, drag, rotation, revoke, lock screen, and background Stop is blocked. The APK was not installed. Emulator/KVM was not re-probed.
- A9 separate Hide remains.
- If `GET /tasks` fails after restore, cards stay unrestored until a later successful dashboard refresh.

## Resume

Stay on `cursor/android-overlay-lifecycle-be14` in `C:\agent\worktrees\a-android-be14`. Do not rewrite `6d0e012` or `3ba4c4e`. Do not push unless asked. Next optional hardware-independent item is A9 Hide-without-stop if product wants it. Device validation of overlay grant, hide, drag, revoke, follow disconnect, and restored task cards waits on an authorized Android runtime.
