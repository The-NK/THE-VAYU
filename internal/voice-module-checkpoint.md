# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers or `docs/ax-current.csv`.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Reset head: `7e5e144b134485d1defdf10fc3a0f05ff929ac46`
- Earlier URL-abort, re-synthesize abort, and signed-out research repairs were left intact.
- Agent B head observed: `bee594b47e0b5dd65f8dc84c7d8a5e771138b2b9`
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `7e5e144`

Coordinator recovery already switched `ResearchPanel` to `sessionAuthorization()` and mapped Hinglish Voice settings through `engineSpeechCode(speechLang)`. This continuation did not redo the signed-out research repair, the URL abort, or the re-synthesize abort.

Inspected and left unchanged:

- `desktop/src/voice.ts`
- `desktop/src/engineSpeech.ts`
- `desktop/src/local.ts`
- `desktop/src/components/ResearchPanel.tsx`
- `desktop/voice_gates.mjs`

Cancellation paths that still hold:

- `stop()` increments `ttsGen` and `listenSeq`, runs cleanup, cancels playback, and clears listening state.
- Recognition, engine, and local callbacks ignore a late result when `active` is false or `listenSeq` has moved on.
- Engine capture aborts the in-flight `/voice/transcribe` wait. A cancelled listen does not upload audio.
- Escape, the main Stop control, mute, and typing stop capture. Playback Stop is `voice.stop()`.
- The speech language selector is disabled while a voice phase is active.
- `ResearchPanel` aborts `/research/query`, `/research/fetch-url`, and `/research/{id}/sources`, ignores a late result, and discards a result after sign-out through `sessionEpoch()`.
- Product Disconnect and 401 paths call `reset()`, which calls `endSession()` and `voice.stop()`. Sign-out then unmounts the paired UI, and `ResearchPanel` cleanup aborts any remaining research wait.

No remaining hardware-independent product defect was found in the voice-owned files this continuation is allowed to edit.

## Probe and observation

Local probe scripts were temporary. They were not committed.

`desktop/voice-remain-probe.mjs` on `7e5e144`, headless Edge, stand-in speech:

- Escape during playback stopped speaking.
- A signed-out URL read sent no fetch and noticed `Pair again with your engine key.`
- A late URL result after sign-out was discarded.
- A late re-synthesize after sign-out was discarded and kept the first answer.
- Isolated `endSession()` without App `reset()` allowed a late stand-in result `"late after sign-out"` into the draft. That is not the product path. Disconnect and 401 call `reset()`, which stops voice.

`desktop/voice-hidden-observe.mjs` on `7e5e144`, headless Edge:

- Hidden at start: false. Dictate started listening. Stand-in tracks were live. Stop was present.
- The observation then forced `document.hidden = true` and dispatched `visibilitychange`.
- After that forced flag: Listening 0, live tracks false, Stop 0.
- Dictate while the flag stayed forced-hidden did not start listening and did not call `getUserMedia` again.

That is an Edge forced-flag observation. The Tauri native window was not observed. This checkpoint does not claim that hiding the Tauri main window sets `document.hidden`.

## AT-306 finding

AT-306 requires active listening with the main window hidden and a visible orb Stop, then capture termination when that Stop is pressed.

On `7e5e144`, `desktop/src/voice.ts` calls `stop()` when `document.hidden` becomes true. `listen()`, `speak()`, and `testMicrophone()` refuse to start while `document.hidden`. `pagehide` always calls `stop()`. If a hide makes `document.hidden` true, capture ends, `micActive` becomes false, and the collapsed orb Stop is not shown. The Edge forced-flag observation matches that source path.

Source inspection of `desktop/src-tauri/src/host.rs` shows main-window `CloseRequested` can call `window.hide()` when the orb stays visible. That is source only. It is not a native-window observation, and it does not show whether that hide sets `document.hidden`.

A second source finding, also without a native-window observation: native orb `stop` while `Listening` is mapped in `App.tsx` to `voice.end.current()` rather than `voice.stop()`. Collapsed Stop is labeled `"Stop listening"`. Finish still ends capture, then starts Understanding. This continuation cannot edit `App.tsx`.

AT-306 remains unverified. Wake stays off.

## Agent B recheck at `bee594b`

In-flight server cancel is still impossible. This continuation did not edit Agent B.

- `/research/query` still creates a research id and cancel event, but stores the live record only after the provider returns (`search.py` line 1267), except for cache, budget, and `cancel: true` early stores.
- `POST /research/{research_id}/cancel` still looks up the stored record, so cancel returns not found during the provider wait.
- `cancel: true` on a new `/research/query` creates a separate cancelled record. It does not cancel the in-flight query, and the client still does not receive the in-flight id before the provider returns.
- The request lock still holds every authenticated route except `/voice/transcribe`, so cancel cannot run while the provider request holds the lock.

Needed from Agent B, not implemented here:

- Return or otherwise expose the in-flight research id before the provider returns.
- Store a cancellable record before that return.
- Keep `POST /research/{research_id}/cancel` reachable while a provider request holds the lock.

Desktop abort stops this client's wait only. It does not cancel the provider, release the request lock, or prove server-side cancel.

## What this continuation changed

- `internal/voice-module-checkpoint.md`: this continuation record, the probe and hidden-page observation, the AT-306 finding, and the backlog below.
- No product code change.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. No physical microphone. Wake stayed off. Timeouts were not weakened.

| Check | Result |
| --- | --- |
| `npx tsc --noEmit` in `desktop` | Passed |
| `node voice_gates.mjs` from `desktop` with Edge | 50 passed |

Stand-in cases filled drafts or research panels only. They did not use a microphone.

## Prioritized backlog

1. Keep wake off. Push-to-talk stays the only capture start.
2. AT-306 remains unverified. If a later native observation shows that hiding the main window sets `document.hidden`, listening cannot stay active and collapsed orb Stop cannot be used. Do not treat the Edge forced-flag observation as that native evidence.
3. Server-side research cancel during a provider wait remains blocked on Agent B: expose the in-flight id, store a cancellable record before the provider returns, and keep cancel reachable while the request lock is held.
4. Spoken English, Hindi, Telugu, and Hinglish dictation is unverified until a physical microphone run exists. Do not treat stand-in or file transcription as that evidence.
5. Live `speech_e2e.mjs` was not run on this continuation.
6. After Agent B exposes an in-flight research id, wire `ResearchPanel` to that id. Until then, keep client abort and late-result ignore only.
7. Native orb collapsed Stop is labeled Stop listening, but while Listening the App maps orb `stop` to Finish. Confirm that mapping on a native window before changing it. `App.tsx` is outside this voice continuation.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` in `C:\agent\worktrees\a-voice-be14` at the continuation commit that records this checkpoint. From `desktop`, run `node voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B.
