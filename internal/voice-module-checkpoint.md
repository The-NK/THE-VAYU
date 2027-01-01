# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers, `docs/ax-current.csv`, or `docs/parallel/native-ledger.csv`. No ledger row is marked verified.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Inspected head: `76c5c6e1a34adab1d186e7b162ffe6e0893626d8`
- Agent B head read: `e1517e1`. This continuation did not edit Agent B or backend research code.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence. This continuation did not re-probe the microphone.

## Inspection on `76c5c6e`

Package V8 inspected voice-owned user-visible notices in `desktop/src/voice.ts` and the in-page voice controls after the display locale changes.

`Testing mic`, `Checking microphone`, `Loading local speech`, `Listening`, `Understanding`, `Speaking`, and `Paused` are internal phase names. The in-page heading and the native orb text render those names through `phaseLabel` in `desktop/src/i18n.ts`. After `en-XA` or `ar-XA`, that mapping shows catalog text. The internal English names stay unchanged because App logic and existing tests compare against them.

Every `notice()` call in `voice.ts` already goes through `voiceText`, `recognitionStopped`, or `speechFailed`. Those tables already follow the display locale. `speechError` is localized in source and is not rendered. The timing suffix is already in the voice copy tables.

`local.ts` and `engineSpeech.ts` can throw `Cancelled`, `Model load failed`, or `Model unavailable`. The listen path does not post those strings. A capture failure without a reason uses the localized local-recognition notice. An engine transcription error keeps the engine message after the localized `Speech failed` wrapper.

Inspection found no remaining voice-owned user-visible English notice after a display-locale change. No voice product code changed.

In-page labels outside `voice.ts` were not changed. `App.tsx`, `SettingsCenter.tsx`, and `i18n.ts` were not edited. The floating orb still has English chrome such as `Mic ON`. That chrome is not a voice notice.

## Product change

- No voice product change.
- No new voice gate was added. The existing locale gate still waits for the muted-microphone notice text.
- Client abort and late-result ignore stay in place. The panel does not post `/research/{id}/cancel`. Server-side cancel is not claimed.
- The old fake-voice gate was not restored. Wake stayed off.

## Agent B dependency

Source read of Agent B `e1517e1`, not a live cancel observation:

- A live query stores a `running` record before provider work.
- `/research/query` still returns the research id only when the request finishes.
- The desktop client has no in-flight id to cancel.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. The gate command ran from `C:\agent\worktrees\a-voice-be14\desktop`. Port 5196 was free before the gate run. The 5173 suites were not run. No physical microphone. Wake stayed off. `session_state` and `security_native` were not run.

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
