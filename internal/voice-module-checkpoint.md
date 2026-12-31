# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers or `docs/ax-current.csv`.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Base commit: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
- Product commit: `77cd16407e6a98cc26e72aedaca7e2d8b2cffd37`
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition, stubbed engine uploads, and Chromium synthetic tracks are not microphone evidence. File transcription is not microphone evidence.

## Already completed. Do not redo

- A typed draft stays when dictation cannot start (mute, missing microphone API, denial, declined cloud recording, ungranted microphone).
- A missing speech model is reported instead of falling back to browser dictation when the paired engine already offers at least one language.
- Voice gates keep the stand-in recognizer when `english.tar.gz` is present by hiding that optional file from the suite.
- Late stand-in and engine transcripts after Stop, Disconnect, or a later session are ignored in the existing gate cases.
- Push-to-talk starts only after Dictate while wake stays off.

## Prioritized backlog

1. **P0 — Client research wait cancel.** Done on this branch. Cancel aborts the desktop `/research/query` wait and ignores a late result. Server-side cancel during the provider wait is still Agent B.
2. **P0 — Stale recognition callbacks.** Done on this branch. Listen generations and cleared recognition handlers ignore results after Stop or a later session.
3. **P0 — English, Hindi, Telugu, and Hinglish workflows without a microphone.** Done on this branch for stand-in and stubbed-engine paths. Hinglish is selectable, uses recognition locale `hi-IN`, and sends engine language `hi`. English (India) uses the local English model path when that file is present.
4. **P1 — Keep completed draft, missing-model, and stand-in repairs.** Kept. Gates now cover 41 stand-in cases.
5. **P1 — Record the Agent B research-cancel interface need.** Recorded below. Not implemented here.
6. **P2 — Physical microphone, Hindi/Telugu/Hinglish spoken clips, and live `speech_e2e.mjs`.** Still blocked on this VM.

## What this branch changed

- `desktop/src/voice.ts`: Hinglish language option; engine and recognition language mapping; English (India) local-model path; listen-generation stale-callback guards.
- `desktop/src/components/ResearchPanel.tsx`: abort the in-flight research wait, ignore a late result, keep Search from being replaced by Cancel during the click, and do not claim server cancel.
- `desktop/voice_gates.mjs`: hardware-independent language, missing-model, stale-callback, and client research-cancel cases.
- `internal/voice-module-checkpoint.md`: this backlog and resume note.

`desktop/voice_lifecycle.mjs` and `desktop/speech_e2e.mjs` were not rewritten. Lifecycle was rerun with Edge.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. No physical microphone.

| Check | Result |
| --- | --- |
| `npx tsc --noEmit` in `desktop` | Passed |
| `node voice_gates.mjs` from `desktop` with Edge | 41 passed. Wake stayed off. No microphone. |
| `node voice_lifecycle.mjs` from `desktop` with Edge | Synthetic-track stop, pagehide, mute, and unmount ended the track. Not microphone evidence. |
| `speech_e2e.mjs` | Not run. Needs a live engine, pairing key, and WAV. File playback would not be microphone evidence. |

Stand-in and stubbed-engine language cases filled the command draft only. They did not send a command and did not use a microphone.

## Defects fixed

- Research Cancel during the first in-flight search did nothing useful, and a later search could cancel a previous stored id.
- A late research result could still fill the panel after Cancel.
- Replacing Cancel with Search in the same click resubmitted the form.
- Late stand-in `onresult` after Stop could still be delivered by a recognizer whose handlers were left attached.
- Hinglish had no separate workflow and would not have mapped to engine language `hi` if added as its own locale.
- English (India) skipped the local English model path used by English (US).

## Agent B interface need

On `origin/cursor/intelligence-backend-3fc5` at `8ac1677`, `/research/query` creates a research id and cancel event, but stores the record only after the provider returns. `POST /research/{research_id}/cancel` looks up that stored record, so cancel returns not found during the provider wait. The request lock still holds cancel for authenticated routes other than `/voice/transcribe`. `/research/query` still does not give the desktop an in-flight id before the provider returns.

Needed from Agent B, not implemented here:

- Return or otherwise expose the in-flight research id before the provider returns.
- Store a cancellable record before that return.
- Keep `POST /research/{research_id}/cancel` reachable while a provider request holds the lock.

Desktop abort stops this client's wait only. It does not cancel the provider, release the request lock, or prove server-side cancel.

## Remaining defects and blockers

- No physical microphone, so spoken English, Hindi, Telugu, and Hinglish dictation is unverified.
- Live `speech_e2e.mjs` was not run.
- Hindi, Telugu, and Hinglish playback voices were not certified on this VM.
- Server-side research cancel during a provider wait remains blocked on Agent B.
- Wake stays off. Hands-free opt-in still does not start capture until Dictate.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` at `77cd16407e6a98cc26e72aedaca7e2d8b2cffd37` in `C:\agent\worktrees\a-voice-be14`. From `desktop`, run `node voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B, `desktop/src-tauri`, `android`, `backend`, `App.tsx`, or historical ledgers. After Agent B exposes an in-flight research id and keeps cancel reachable during the provider wait, wire `ResearchPanel` to that id. Until then, keep client abort and late-result ignore only. Physical microphone certification remains a later independent step.
