# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers, `docs/ax-current.csv`, or `docs/parallel/native-ledger.csv`. No ledger row is marked verified.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Inspected head: `7a679434b4cb24ef3bbb0f069ca65c0641757ad5`
- Playback Stop repair already on this head: `89aba8a` shows Speaking even when Edge starts speech without `onstart`, and Stop ends that playback.
- Agent B head read: `bd25b64bdef46f975f0f2206573e8707e6164917`. This continuation did not edit Agent B or backend research code.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `7a67943`

Package V1 inspected capture cancel, playback Stop, stale callbacks, and English, Hindi, Telugu, and Hinglish draft handling.

Owned files inspected:

- `desktop/src/voice.ts`
- `desktop/src/components/ResearchPanel.tsx`
- `desktop/voice_gates.mjs`

Also read, and left unchanged: `desktop/src/engineSpeech.ts`, `desktop/src/local.ts`.

Findings that still hold:

- `stop()` increments `ttsGen` and `listenSeq`, runs cleanup, cancels playback, and clears listening state.
- Recognition, engine, and local callbacks ignore a late result when the session is inactive or `listenSeq` has moved on.
- Stop during Listening or Understanding ends capture. A cancelled engine listen does not upload audio. A late engine transcript after cancel does not replace the draft.
- Playback enters Speaking when speech starts. The current gate uses Edge's real local voices, wraps speak and cancel, and checks that Stop ends playback.
- Stand-in and stubbed engine drafts for `en-US`, `en-IN`, `hi-IN`, `hinglish`, and `te-IN` stay editable. Hinglish recognition uses `hi-IN`. Engine uploads send `en`, `hi`, or `te`. A missing Hindi, Hinglish, or Telugu model keeps the typed draft.
- The speech language selector is disabled while a voice phase is active.
- `ResearchPanel` still aborts the desktop research, URL, and re-synthesize waits and ignores a late result. It does not post `/research/{id}/cancel`, because the client still has no in-flight id.

No genuine hardware-independent product defect was found. No product code change was made.

## Agent B dependency

Source read of Agent B `bd25b64`, not a live cancel observation:

- A live query stores a `running` record before provider work (`search.py` line 708).
- `cancel()` still requires that stored record.
- The provider loop checks the cancel flag.
- `/research/query` still returns the research id only when the request finishes.
- The desktop client has no in-flight id to cancel.

This branch's own engine still stores the record when the query returns. The local engine on this branch was not re-tested for the B change.

Keep client abort and late-result ignore. Do not claim server-side cancel. After Agent B exposes the in-flight id, wire `ResearchPanel` to that id.

## What this continuation changed

- `internal/voice-module-checkpoint.md`: this V1 inspection, the no-change finding, the gate count, and the remaining blockers.
- No product code change.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. No physical microphone. Wake stayed off. `session_state` and `security_native` were not run.

| Check | Result |
| --- | --- |
| `node desktop/voice_gates.mjs` with Edge | 51 passed |

Stand-in cases filled drafts only. They did not use a microphone. The playback Stop case used Edge local voices and did not start audio.

## Remaining blockers

1. Keep wake off. Push-to-talk stays the only capture start.
2. Spoken English, Hindi, Telugu, and Hinglish dictation is unverified until a physical microphone run exists. Do not treat stand-in or file transcription as that evidence.
3. Server-side research cancel remains blocked on the desktop client receiving an in-flight research id. Agent B `bd25b64` stores a running record before provider work, but `/research/query` still returns the id only when the request finishes.
4. AT-306 remains unverified. This continuation does not claim a Tauri hide observation.
5. Live `speech_e2e.mjs` was not run on this continuation.
6. Release stays **NOT READY**.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` in `C:\agent\worktrees\a-voice-be14` at the continuation commit that records this checkpoint. From the repository root, run `node desktop/voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B. Do not mark any ledger row verified.
