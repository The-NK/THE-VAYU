# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers, `docs/ax-current.csv`, or `docs/parallel/native-ledger.csv`. No ledger row is marked verified.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Inspected head: `96935c53b78ef74c109ba0f08666436acff491aa`
- Agent B head read: `d2507e2`. This continuation did not edit Agent B or backend research code.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence. This continuation did not re-probe the microphone.

## Inspection on `96935c5`

Package V10 inspected `desktop/src/local.ts` and `desktop/src/engineSpeech.ts` for a user-visible error that stays English after the display locale changes.

`local.ts` throws `Cancelled`, `Model load failed`, and `Model unavailable`. `engineSpeech.ts` throws `Cancelled`. Those throws are not posted as notices. `useVoice` catches a failed `prepare` or `capture` setup and posts the localized `voiceUnavailable` notice, except a microphone denial, which posts the localized `micDenied` notice. A cancel after Stop is ignored because the listen generation is no longer live.

A local recognizer error calls `fail` with no reason. `useVoice` then posts the localized `localFailed` notice. An engine transcription failure that is not an `ApiError` also posts that localized notice.

`engineSpeech.ts` forwards an `ApiError` message into `speechFailed`. The `Speech failed` wrapper already follows the display locale. An engine detail inside that message may stay as returned. The existing crash gate still matches the English engine detail on the English display locale.

`client.ts` can place its own English sentences into that `ApiError` message, including `Pair again with your engine key.`, `Update Vayu to match this engine, then pair again.`, and `Engine unavailable`. Those sentences are not authored in `local.ts` or `engineSpeech.ts`. This continuation did not edit `client.ts`.

Inspection found no user-visible error string authored in `local.ts` or `engineSpeech.ts` that stays English after a display-locale change. No voice product code changed.

## Product change

- No voice product change.
- No new voice gate was added.
- Client abort and late-result ignore stay in place. The panel does not post `/research/{id}/cancel`. Server-side cancel is not claimed.
- The old fake-voice gate was not restored. Wake stayed off.

## Agent B dependency

Source read of Agent B `d2507e2`, not a live cancel observation:

- A live query stores a `running` record before provider work.
- `/research/query` still returns the research id only when the request finishes.
- The desktop client has no in-flight id to cancel.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. The gate command ran from `C:\agent\worktrees\a-voice-be14\desktop`. Port 5196 was not listening before the gate run. The 5173 suites were not run. No physical microphone. Wake stayed off. `session_state` and `security_native` were not run.

| Check | Result |
| --- | --- |
| `node voice_gates.mjs` with Edge | 57 passed |

Stand-in cases filled drafts only. They did not use a microphone. The playback Stop case used Edge local voices and did not start audio.

## Remaining blockers

1. Keep wake off. Push-to-talk stays the only capture start.
2. Spoken English, Hindi, Telugu, and Hinglish dictation is unverified until a physical microphone run exists. Do not treat stand-in or file transcription as that evidence.
3. Server-side research cancel remains blocked because `/research/query` still returns the id only when the request finishes, and the desktop client has no in-flight id.
4. The remote HTTPS pairing notice was not exercised on the localhost engine.
5. AT-306 remains unverified. This continuation does not claim a Tauri hide observation.
6. Release stays **NOT READY**.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` in `C:\agent\worktrees\a-voice-be14` at the continuation commit that records this checkpoint. From `desktop`, run `node voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B, `App.tsx`, or `SettingsCenter.tsx`. Do not mark any ledger row verified.

Coordinator continuation V11 `54d7716d6c9a8e58f3af4505d8888c088c3c1724`: client-authored speech-failed sentences follow the display locale. Integrated voice gates passed 58. Wake stayed off. Stand-in recognition is not microphone evidence.
