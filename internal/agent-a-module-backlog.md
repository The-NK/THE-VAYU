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

- Presentation-mode private preview hiding is on this branch. The browser stand-in masked the task preview. This VM reported presentation mode false. Real presentation mode was not entered.
- Android restore retry and single follow ownership are integrated. Later coordinator rerun after the routines and memory failed-read repair: 88 tests, 0 failures, 1 skipped.
- Voice URL abort, re-synthesize abort, and signed-out research fail-closed requests are integrated. Coordinator voice gates: 50 passed. Wake stayed off.
- Late logout, mixed-account lists, orb snap persistence, native settings temp recovery, orb keyboard placement, drag cancel, Hinglish settings pack mapping, and serialized session-store writes are integrated after independent reruns.
- Failed Android routines and memory reads, foreign task-list isolation, existing-catalog Settings strings, and keyboard orb place restore are integrated after independent reruns.
- Device overlay behavior, real lock screen, second display, microphone, native orb window, and real presentation mode remain unobserved.

## Next executable package

1. UI: collapsed native orb Stop while Listening maps to finish. The in-page orb Stop cancels. Fix the native mapping and add a regression. Do not treat this as a native-window observation.
2. Android: a failed audit or security-status read still writes an empty default and can clear previously shown state. Confirm and fix with unit tests if the defect is real.
3. Voice: attach the session abort to research fetch if the in-flight wait still ignores disconnect. Do not implement Agent B cancel.
4. Security: inspect remaining fail-closed gaps in owned files. Presentation masking of the Inspector dump is App-owned.
5. Windows: expanded lock-hide restore is integrated in `6e973c8`. Coordinator cargo: 44 passed, 38 ignored. Native window and real lock screen were not observed.
6. Do not re-probe missing hardware. Do not implement Agent B research cancel on this branch.

## External blockers

- Android runtime, Docker, second display, microphone, NVDA, TalkBack, real lock screen, real presentation mode
- Agent B in-flight research cancel. Rechecked on `bee594b`: cancel still requires a stored record, and the live query stores that record when it returns.

