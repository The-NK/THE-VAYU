# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers, `docs/ax-current.csv`, or `docs/parallel/native-ledger.csv`. No ledger row is marked verified.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Inspected head: `ef347ad1dc82a3535f8d880bc0db718e24c7ceae`
- Agent B head read: `e1517e1`. This continuation did not edit Agent B or backend research code.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence. This continuation did not re-probe the microphone.

## Inspection on `ef347ad`

Package V9 inspected `desktop/src/components/ResearchPanel.tsx` for a user-visible string that stays English after the display locale changes and does not go through `researchCopy()`.

Panel labels, placeholders, badges, and notices already read from the research copy tables. English text stays the same, including `Research query` and `Stopped waiting. A late result will be ignored.`

`Session ended.` is an `AbortError` message. Abort paths return without posting that text as a notice.

These visible values are engine-supplied and may stay as returned:

- `caps.active_scope`, with underscores replaced by spaces
- `caps.limitation_notice`
- fetched URL title, retrieval status, error, and preview text
- research status, answer, outline, and uncertainty note
- evidence title, domain, snippet, and URL
- other engine error details after redaction and underscore replacement

Date formatting uses the browser locale. It is not a panel-authored English string.

Inspection found no remaining panel-authored user-visible string that stays English and skips `researchCopy()`. No voice product code changed.

## Product change

- No voice product change.
- No new voice gate was added. Existing gates still query the English research strings.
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
