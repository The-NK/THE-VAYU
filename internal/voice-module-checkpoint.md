# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers, `docs/ax-current.csv`, or `docs/parallel/native-ledger.csv`. No ledger row is marked verified.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Inspected head: `7f9e2caf21647c924b1e946066fb3740597125ec`
- Agent B head read: `4327e26`. This continuation did not edit Agent B or backend research code.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `7f9e2ca`

Package V4 localized the ResearchPanel labels and the stop and unavailable notices that stayed English after the display locale changed.

Owned file changed:

- `desktop/src/components/ResearchPanel.tsx`

English strings queried by current voice gates stay the same: `Research query`, `Cancel`, `Read URL`, `Search`, and `Stopped waiting. A late result will be ignored.`

## Product change

- ResearchPanel labels now follow the display locale. English labels stay the same.
- The stop notice and the unavailable notice follow the display locale. English still reads `Stopped waiting. A late result will be ignored.` and `Search provider unavailable. No fabricated answer generated.`
- `ar-XA` strings are layout-test catalog text, not verified translations.
- `desktop/voice_gates.mjs` checks that `en-XA` and `ar-XA` change the research query label, and that the `en-XA` stop and unavailable notices follow that locale. English labels return after the locale is restored.
- Client abort and late-result ignore stay in place. The panel does not post `/research/{id}/cancel`. Server-side cancel is not claimed.
- The old fake-voice gate was not restored. Wake stayed off.

## Left unchanged

These ResearchPanel notices still stay English after a display-locale change. They are error fallbacks, not the stop or unavailable notices:

- `Research query failed.`
- `Could not re-synthesize.`
- `URL fetch blocked or failed.`
- Pairing, origin, and secret-rejection errors from the research request helper

## Agent B dependency

Source read of Agent B `4327e26`, not a live cancel observation:

- A live query stores a `running` record before provider work.
- `/research/query` still returns the research id only when the request finishes.
- The desktop client has no in-flight id to cancel.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Commands ran from `C:\agent\worktrees\a-voice-be14\desktop`. Port 5196 was free before the passing gate run. No physical microphone. Wake stayed off. `session_state` and `security_native` were not run.

| Check | Result |
| --- | --- |
| `npm run typecheck` | passed |
| `node voice_gates.mjs` with Edge | 54 passed |

Stand-in cases filled drafts only. They did not use a microphone. The playback Stop case used Edge local voices and did not start audio.

## Remaining blockers

1. Keep wake off. Push-to-talk stays the only capture start.
2. Spoken English, Hindi, Telugu, and Hinglish dictation is unverified until a physical microphone run exists. Do not treat stand-in or file transcription as that evidence.
3. Server-side research cancel remains blocked because `/research/query` still returns the id only when the request finishes, and the desktop client has no in-flight id.
4. The command-surface accessible name `Speech language` stays English. `App.tsx` was not edited.
5. ResearchPanel error fallbacks other than the stop and unavailable notices stay English.
6. AT-306 remains unverified. This continuation does not claim a Tauri hide observation.
7. Release stays **NOT READY**.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` in `C:\agent\worktrees\a-voice-be14` at the continuation commit that records this checkpoint. From `desktop`, run `npm run typecheck` and `node voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B, `App.tsx`, or `SettingsCenter.tsx`. Do not mark any ledger row verified.
