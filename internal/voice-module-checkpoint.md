# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers or `docs/ax-current.csv`.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Reset head: `5f1245a462b1083eedc16fc39dc54fc7745e8c94` (`origin/cursor/native-product-agent-a-be14`)
- Continuation commit: `47c1f838af5bae594e056b258a1ffe83e401ffe7`
- Earlier voice commits were already integrated on that head, including language mapping, stale-callback guards, client research-query abort, and Escape abort of an in-flight research wait.
- Agent B head observed: `origin/cursor/intelligence-backend-3fc5` at `b041bd71b5a5fc7f2028ad101a3efc9c426cc133`
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `5f1245a`

Language selection, stale recognition callbacks, voice Stop, and client abort of an in-flight `/research/query` wait were already present. Escape already stopped stand-in listening.

Two genuine remaining hardware-independent defects were present in `ResearchPanel`:

- Escape did not abort an in-flight `/research/fetch-url` wait, and a late URL preview could still appear.
- After a finished search, the panel still held the completed abort controller, so Escape reported that it had stopped waiting.

Voice Stop during dictation still stops only capture. Research Cancel remains available for an in-flight query. That split was left as is.

## Agent B recheck at `b041bd7`

In-flight server cancel is still impossible.

- `/research/query` still creates a research id and cancel event, but stores the record only after the provider returns, except for cache, budget, and `cancel: true` early returns.
- `POST /research/{research_id}/cancel` still looks up the stored record, so cancel returns not found during the provider wait.
- `cancel: true` on a new `/research/query` creates a separate cancelled record. It does not cancel the in-flight query, and the client still does not receive the in-flight id before the provider returns.
- The request lock still holds every authenticated route except `/voice/transcribe`, so cancel cannot run while the provider request holds the lock.

Needed from Agent B, not implemented here:

- Return or otherwise expose the in-flight research id before the provider returns.
- Store a cancellable record before that return.
- Keep `POST /research/{research_id}/cancel` reachable while a provider request holds the lock.

Desktop abort stops this client's wait only. It does not cancel the provider, release the request lock, or prove server-side cancel.

## What this continuation changed

- `desktop/src/components/ResearchPanel.tsx`: abort an in-flight URL read on Escape or unmount, ignore a late preview, and clear finished abort controllers so Escape after a completed search does not claim a wait was stopped.
- `desktop/voice_gates.mjs`: Escape listening, Escape URL-read abort, and Escape after a finished search.
- `internal/voice-module-checkpoint.md`: this continuation record.

`desktop/src/voice.ts` was inspected and left unchanged.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. No physical microphone. Wake stayed off.

| Check | Result |
| --- | --- |
| `npx tsc --noEmit` in `desktop` | Passed |
| `node voice_gates.mjs` from `desktop` with Edge | First attempt timed out on `page.goto` to the Vite origin. Immediate rerun: 45 passed. |

Stand-in cases filled drafts or research panels only. They did not use a microphone.

## Remaining defects and blockers

- No physical microphone, so spoken English, Hindi, Telugu, and Hinglish dictation is unverified.
- Live `speech_e2e.mjs` was not run.
- Server-side research cancel during a provider wait remains blocked on Agent B.
- Wake stays off.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` at `47c1f838af5bae594e056b258a1ffe83e401ffe7` in `C:\agent\worktrees\a-voice-be14`. From `desktop`, run `node voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B. After Agent B exposes an in-flight research id and keeps cancel reachable during the provider wait, wire `ResearchPanel` to that id. Until then, keep client abort and late-result ignore only.
