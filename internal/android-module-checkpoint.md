# Android module checkpoint

Release stays **NOT READY**. This file is the Agent A Android overlay-lifecycle backlog. It does not change historical ledgers, `docs/ax-current.csv`, desktop, backend, or Agent B.

- Worker branch: `cursor/android-overlay-lifecycle-be14`
- Worktree: `C:\agent\worktrees\a-android-be14`
- Base commit: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
- Product commit: `6d0e012d71b8fb13b8e53dcc951326006a303308`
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

## Prioritized backlog

| Pri | ID | Contract | Defect / missing behavior | Status |
| --- | --- | --- | --- | --- |
| P0 | A1 | R10.04, R10.05, R32.02, R32.03, AT-048, ADR-004 | Overlay stayed drawn over banking, password, authenticator, and permission-prompt packages. | Fixed in `6d0e012`. Overlay hides while those packages are foreground if the scoped accessibility bridge is enabled. Device observation remains open. |
| P0 | A2 | R19.03, R29.09, R139.05, secure storage / reconnect | Session token lived only in memory, so process death forced a new one-time code. | Fixed in `6d0e012`. Token and conversation id persist in EncryptedSharedPreferences. Pairing code is not stored. |
| P0 | A3 | R29.09 | Conversation `session_id` reset on every ViewModel create. | Fixed in `6d0e012`. Restored sessions keep the saved id. Pairing again still starts a new id. |
| P1 | A4 | R10.06, EXEC-176 | Overlay used a hardcoded 144 px corner with no density, inset, IME, rotation clamp, or drag. | Fixed in `6d0e012` in code. Drag/rotation still need a device. |
| P1 | A5 | R139.03, R139.04 | Show orb used `startService`; Safety Stop used `startService(ACTION_STOP)`. | Fixed in `6d0e012`: `startForegroundService` / `stopService`. Notification Stop remains. Device observation remains open. |
| P1 | A6 | R10.02, R139.01 | Overlay grant still jumps to system settings without an extra in-context confirmation dialog. Safety copy already explains the typed fallback. | Open |
| P1 | A7 | R139.06 | `follow()` retries while a task stays `EXECUTING` and the PC is unreachable. Recovery works after reconnect; prolonged disconnect is not labeled separately. | Open |
| P2 | A8 | R139.05 | Pairing VIEW intent after process death was skipped when `savedInstanceState != null`. | Fixed in `6d0e012` for the unpaired case. Device process-death check remains open. |
| P2 | A9 | R10.03 | Overlay has Stop, not a separate Hide that keeps the service. | Open, low |
| P2 | A10 | R10.09, R32.07, R139.09, AT-046..049, AT-156 | Device/emulator overlay, rotation, lock-screen, and revocation traces are unobserved. | Blocked: no usable Android virtualization on this VM |

## Tests

Command: `android\gradlew.bat testDebugUnitTest` in `C:\agent\worktrees\a-android-be14`

- Result: **71 tests, 0 failures, 1 skipped** (`EnginePairingTest.liveEngine` without `VAYU_LIVE_LINK`)
- Original suite preserved: 54 tests including the expected liveEngine skip
- New coverage: overlay protection/lifecycle, overlay layout clamp/drag math, pairing-link restore, secure-storage keys, encrypted session restore and conversation-id reconnect

Debug APK rebuilt, not installed:

- Path: `android/app/build/outputs/apk/debug/app-debug.apk`
- Size: 17757417 bytes
- SHA-256: `7689C8A69A4F275523BC2E17E4134DA37460A24CEE62FBACD219311DF6D75C7F`

## Remaining defects and blockers

- Overlay hide on protected apps depends on the user enabling the scoped accessibility service. Without it, package identity is unknown and the orb can still draw.
- Device/emulator evidence for overlay grant, drag, rotation, revoke, lock screen, and background Stop is blocked. This VM and a probed Ubuntu worker lack usable virtualization. The APK was not installed.
- A6 overlay-grant confirmation dialog, A7 prolonged-disconnect labeling, and A9 separate Hide remain.
- After process death, in-flight task cards are not re-fetched; the phone restores the session and conversation id only.

## Resume

Stay on `cursor/android-overlay-lifecycle-be14` in `C:\agent\worktrees\a-android-be14`. Do not push unless asked. Next hardware-independent slice: add an in-context overlay-grant explanation dialog (A6) and label a prolonged `follow()` disconnect without inventing a completed result (A7). Device validation of overlay hide, drag, revoke, and background Stop waits on an authorized Android runtime.
