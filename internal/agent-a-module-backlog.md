# Agent A module backlog

Base: `15545af3e2d6541476aa8da484b68fcda4d6efb8`. PR #10. Release stays **NOT READY**. Central AX ledger and historical ledgers stay unchanged. No parallel row is marked verified by this backlog.

## Packages

| Module | Worker branch | Ownership | Completion criteria |
| --- | --- | --- | --- |
| Windows native and recovery | `cursor/windows-native-recovery-be14` | `desktop/src-tauri/**` | Hardware-independent defects fixed, cargo unit tests run, live suite only if control behavior changes, checkpoint written |
| Android application and overlay | `cursor/android-overlay-lifecycle-be14` | `android/**` | Overlay, pairing, permission, storage and reconnect unit coverage updated, `testDebugUnitTest` run, no device install |
| Voice, speech and cancellation | `cursor/voice-speech-cancel-be14` | `desktop/src/voice.ts`, `ResearchPanel.tsx`, voice test scripts | Client cancellation and language workflow defects fixed without enabling wake, `voice_gates.mjs` run, Agent B cancel left untouched |
| Premium UI and accessibility | `cursor/premium-ui-a11y-be14` | desktop components, styles, settings, diamond and session-state suites | Keyboard, contrast, motion, scale and narrow-layout defects fixed, browser suites rerun after UI changes |
| Native security and permissions | `cursor/native-security-permissions-be14` | desktop API, native session bridge, session helpers, pairing and boundary scripts | Stale session, permission and secret-handling defects fixed without weakening the permission policy |

## Already preserved

- Origin allowlist includes `https://tauri.localhost`
- Overlay revocation stops the Android overlay service in code
- Desktop session resume stores a DPAPI token and does not save the pairing key
- PC control starts disabled after process start
- Wake stays off

## Continuation status

- Android, voice, and security slices were integrated after independent reruns. Device overlay behavior remains unobserved.
- UI commits are held back after a diamond 320px failure: the collapsed orb intercepted the Assistant button.
- Windows recovery is still unfinished.

## External blockers

- Android runtime, Docker, second display, microphone, NVDA, TalkBack, real lock screen
- Agent B in-flight research cancel. Rechecked on `ef8f82e`: cancel still requires a stored record, and the live query stores that record when it returns.

