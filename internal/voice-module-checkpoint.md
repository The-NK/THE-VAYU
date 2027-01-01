# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers, `docs/ax-current.csv`, or `docs/parallel/native-ledger.csv`. No ledger row is marked verified.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Inspected head: `1bca8c15a74346fe3652fd2bdb55bb1b7dec1372`
- Agent B head read: `3c22522`. This continuation did not edit Agent B or backend research code.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `1bca8c15`

Package V7 inspected user-visible research notices in `desktop/src/components/ResearchPanel.tsx` after the display locale changes.

The remaining panel-authored English fallback was `Engine unavailable`, used when an engine error response has no `detail`. Localized stop, unavailable, query-failed, re-synthesize, URL, revision, sensitive-input, origin, session-limit, pair-again, update-engine, and HTTPS notices were already present.

`Session ended.` is an `AbortError` message. Abort paths return without posting that text as a notice. `fetchedDoc.error` is engine-provided text, not a panel notice. Other engine details still pass through redaction and underscore replacement.

Because that fallback was the only remaining panel-authored research notice that stayed English after a locale change, this change localizes only that fallback.

## Product change

- The empty engine-error fallback now follows the display locale. English text stays `Engine unavailable`.
- `ar-XA` strings are layout-test catalog text, not verified translations.
- Secret redaction is unchanged.
- `desktop/voice_gates.mjs` switches the display locale to `en-XA`, fails the research call with an empty error detail, and waits for that notice's own text. It does not wait for the first alert, because clicking Research mode leaves the research-mode alert up. English is restored and the English fallback is asserted.
- Client abort and late-result ignore stay in place. The panel does not post `/research/{id}/cancel`. Server-side cancel is not claimed.
- The old fake-voice gate was not restored. Wake stayed off.

## Agent B dependency

Source read of Agent B `3c22522`, not a live cancel observation:

- A live query stores a `running` record before provider work.
- `/research/query` still returns the research id only when the request finishes.
- The desktop client has no in-flight id to cancel.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Commands ran from `C:\agent\worktrees\a-voice-be14\desktop`. Port 5196 was free before the passing gate run. No physical microphone. Wake stayed off. `session_state` and `security_native` were not run.

| Check | Result |
| --- | --- |
| `npm run typecheck` | passed |
| `node voice_gates.mjs` with Edge | 57 passed |

Stand-in cases filled drafts only. They did not use a microphone. The playback Stop case used Edge local voices and did not start audio.

## Remaining blockers

1. Keep wake off. Push-to-talk stays the only capture start.
2. Spoken English, Hindi, Telugu, and Hinglish dictation is unverified until a physical microphone run exists. Do not treat stand-in or file transcription as that evidence.
3. Server-side research cancel remains blocked because `/research/query` still returns the id only when the request finishes, and the desktop client has no in-flight id.
4. The command-surface accessible name `Speech language` stays English. `App.tsx` was not edited.
5. The remote HTTPS pairing notice was not exercised on the localhost engine.
6. AT-306 remains unverified. This continuation does not claim a Tauri hide observation.
7. Release stays **NOT READY**.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` in `C:\agent\worktrees\a-voice-be14` at the continuation commit that records this checkpoint. From `desktop`, run `npm run typecheck` and `node voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B, `App.tsx`, or `SettingsCenter.tsx`. Do not mark any ledger row verified.
