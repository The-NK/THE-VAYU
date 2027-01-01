# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers, `docs/ax-current.csv`, or `docs/parallel/native-ledger.csv`. No ledger row is marked verified.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Inspected head: `f8633335d6adf09015b2f9848de827f6ac269992`
- Agent B head read: `4327e26`. This continuation did not edit Agent B or backend research code.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `f863333`

Package V6 localized the ResearchPanel helper errors that stayed English after the display locale changed:

- sensitive-input, origin, and session-limit notices in `explainResearchError`
- `Pair again with your engine key.`
- `Update Vayu to match this engine, then pair again.`
- `HTTPS required for remote pairing.`

Those strings live in `desktop/src/components/ResearchPanel.tsx`. Secret redaction is unchanged. English text stays the same.

## Product change

- The helper errors now follow the display locale. English text stays the same.
- `ar-XA` strings are layout-test catalog text, not verified translations.
- `desktop/voice_gates.mjs` waits for each `en-XA` helper notice by that notice's text, then restores English and waits for `Pair again with your engine key.`
- The existing redaction gate still checks that bearer tokens and pairing-shaped secrets are redacted.
- The HTTPS notice is localized in source. The voice gate uses the localhost engine, so that remote-pairing path was not exercised.
- Client abort and late-result ignore stay in place. The panel does not post `/research/{id}/cancel`. Server-side cancel is not claimed.
- The old fake-voice gate was not restored. Wake stayed off.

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
| `node voice_gates.mjs` with Edge | 56 passed |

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
