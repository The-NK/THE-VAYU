# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers or `docs/ax-current.csv`.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Reset head: `6be924fdbd330987e616842808b9b04af9763725`
- Earlier URL-abort and re-synthesize abort repairs were left intact.
- Agent B head observed: `5f62b4450a99ac052b546a4565df558f579f47f8`
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `6be924f`

Language selection, stale recognition callbacks, voice Stop, client abort of in-flight research, URL, and re-synthesize waits were already present. Escape already stopped stand-in listening and playback.

One genuine remaining hardware-independent defect was present in `ResearchPanel`:

- `enginePost` always sent `Authorization: "Bearer " + sessionToken()`. After sign-out, `sessionToken()` is empty, so the panel could send `Bearer ` and it did not use the session client's redaction path.

`desktop/src/voice.ts`, `desktop/src/engineSpeech.ts`, `desktop/src/local.ts`, and `desktop/src/api/client.ts` were inspected and left unchanged.

## Agent B recheck at `5f62b44`

In-flight server cancel is still impossible. This continuation did not edit Agent B.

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

- `desktop/src/components/ResearchPanel.tsx`: refuse a signed-out research request before any engine call, send only a non-empty session bearer, discard a late result after sign-out, and redact bearer tokens and pairing-shaped secrets from engine errors.
- `desktop/voice_gates.mjs`: signed-out search sends no empty bearer, research errors are redacted, and a result after sign-out is discarded.
- `internal/voice-module-checkpoint.md`: this continuation record and the backlog below.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. No physical microphone. Wake stayed off.

| Check | Result |
| --- | --- |
| `npx tsc --noEmit` in `desktop` | Passed |
| `node voice_gates.mjs` from `desktop` with Edge | First attempt failed because the redaction case read the existing Research mode alert. After the case waited for the error notice: 50 passed. |

Stand-in cases filled drafts or research panels only. They did not use a microphone.

## Prioritized backlog

1. Keep wake off. Push-to-talk stays the only capture start.
2. Server-side research cancel during a provider wait remains blocked on Agent B: expose the in-flight id, store a cancellable record before the provider returns, and keep cancel reachable while the request lock is held.
3. Spoken English, Hindi, Telugu, and Hinglish dictation is unverified until a physical microphone run exists. Do not treat stand-in or file transcription as that evidence.
4. Live `speech_e2e.mjs` was not run on this continuation.
5. After Agent B exposes an in-flight research id, wire `ResearchPanel` to that id. Until then, keep client abort and late-result ignore only.
6. Settings language copy for Hinglish still uses `speechLang.split("-")[0]`, so the Voice settings line can miss the Hindi engine pack even though dictation already maps Hinglish to `hi`. That file is outside this continuation.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` in `C:\agent\worktrees\a-voice-be14` at the continuation commit that records this checkpoint. From `desktop`, run `node voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B.
