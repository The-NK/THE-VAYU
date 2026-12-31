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

- Android, voice, security, Windows, and UI slices are integrated after independent reruns.
- The 320px Assistant intercept is fixed on this branch. A saved orb at `{x:16,y:16}` rendered at `{x:16,y:76}` and the Assistant click succeeded.
- Windows live suite: full-suite `live_9` misses at p95 106 ms and 101 ms, quiet isolated pass at 86 ms, later full suite 38 passed with p95 63 ms. Gate stays 100 ms.
- Device overlay behavior, real lock screen, second display, and microphone remain unobserved.

## Next executable package

1. P0 Windows: hide private orb previews in presentation mode (R138.09).
2. P1 Android: retry task restore when the first `GET /tasks` fails.
3. P1 UI: apply the stored `orbSnapEdge` to the in-page orb.
4. P2 UI: settings section keyboard movement and remaining untranslated strings, without a full rewrite.

## External blockers

- Android runtime, Docker, second display, microphone, NVDA, TalkBack, real lock screen
- Agent B in-flight research cancel. Rechecked on `b041bd7`: cancel still requires a stored record, and the live query stores that record when it returns.

