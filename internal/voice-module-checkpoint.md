# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers, `docs/ax-current.csv`, or `docs/parallel/native-ledger.csv`. No ledger row is marked verified.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Inspected head: `72b8ee6f56f95fcc1e308eef3b8bc832e36b2b11`
- V2 is already integrated on this head.
- Agent B head read: `4327e26`. This continuation did not edit Agent B or backend research code.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `72b8ee6`

Package V3 inspected `desktop/src/voice.ts`, `desktop/src/engineSpeech.ts`, `desktop/src/local.ts`, and `desktop/src/components/ResearchPanel.tsx` for a remaining voice-owned announcement or label that stays English after the display locale changes.

Findings:

- Speech language labels and voice notices already follow the display locale. English strings used by current tests stay the same.
- `engineSpeech.ts` passes the engine error detail. `voice.ts` announces the localized speech-failure text.
- `local.ts` load errors are not announced as those English strings. A failed local prepare becomes the localized voice-unavailable notice.
- Internal phase names stay English. `App.tsx` displays them through the catalog. Current tests use those English phase names.
- Observed with Edge: after the display locale changed to `en-XA`, an unnamed microphone stayed `Microphone 1` and an unnamed speaker stayed `Speaker 2`. Those fallback labels are produced in `voice.ts` and were kept from the last device scan.

`ResearchPanel` research labels and notices stay English. They are research copy, not a voice-owned announcement. This package did not localize them.

## Product change

- `desktop/src/voice.ts` refreshes the device list when the display locale changes, so unnamed microphone and speaker fallbacks follow the new locale. English fallbacks stay `Microphone N` and `Speaker N`.
- `desktop/src/components/ResearchPanel.tsx` cancel comment now says Agent B stores a running record before provider work, `/research/query` still returns the id only when the request finishes, and the desktop wait has no in-flight id.
- `desktop/voice_gates.mjs` checks that an unnamed microphone label follows `en-XA` and returns to `Microphone 1` when English is restored.
- Client abort and late-result ignore stay in place. The panel does not post `/research/{id}/cancel`. Server-side cancel is not claimed.
- The old fake-voice gate was not restored. Wake stayed off.

## Agent B dependency

Source read of Agent B `4327e26`, not a live cancel observation:

- A live query stores a `running` record at `search.py` line 708, before provider work.
- `cancel()` still requires that stored record.
- `/research/query` still returns the research id only when the request finishes.
- The desktop client has no in-flight id to cancel.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Commands ran from `C:\agent\worktrees\a-voice-be14\desktop`. Port 5196 was free before the passing gate run. No physical microphone. Wake stayed off. `session_state` and `security_native` were not run.

| Check | Result |
| --- | --- |
| `npm run typecheck` | passed |
| `node voice_gates.mjs` with Edge | 53 passed |

Stand-in cases filled drafts only. They did not use a microphone. The playback Stop case used Edge local voices and did not start audio.

## Remaining blockers

1. Keep wake off. Push-to-talk stays the only capture start.
2. Spoken English, Hindi, Telugu, and Hinglish dictation is unverified until a physical microphone run exists. Do not treat stand-in or file transcription as that evidence.
3. Server-side research cancel remains blocked because `/research/query` still returns the id only when the request finishes, and the desktop client has no in-flight id.
4. The command-surface accessible name `Speech language` stays English. `App.tsx` was not edited.
5. ResearchPanel labels and notices stay English. This package did not treat that research copy as a voice-owned announcement.
6. AT-306 remains unverified. This continuation does not claim a Tauri hide observation.
7. Release stays **NOT READY**.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` in `C:\agent\worktrees\a-voice-be14` at the continuation commit that records this checkpoint. From `desktop`, run `npm run typecheck` and `node voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B, `App.tsx`, or `SettingsCenter.tsx`. Do not mark any ledger row verified.
