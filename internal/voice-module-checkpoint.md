# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers or `docs/ax-current.csv`.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Reset head: `9dffc11a631fd7efd2fec3cf5999cda58e4c99ea`
- Earlier URL-abort, re-synthesize abort, signed-out research, and remaining-cancellation records were left intact.
- Agent B head last observed: `bee594b47e0b5dd65f8dc84c7d8a5e771138b2b9`. This continuation did not edit Agent B.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `9dffc11`

The security checkpoint recorded that `ResearchPanel.tsx` fetch is not aborted by `endSession()`. That helper still does not attach the session abort signal. This continuation inspected the product disconnect and 401 paths instead of treating the missing signal as a product defect by itself.

`ResearchPanel` already owns abort controllers for `/research/query`, `/research/fetch-url`, and `/research/{id}/sources`. Unmount cleanup increments those generation counters and aborts the three controllers.

Product sign-out paths:

- Disconnect calls `vayuApi.logout()`, then `reset()`. `logout()` calls `endSession()` in its `finally` block. `reset()` calls `endSession()` again and `connect(false)`.
- `lostSession()` on 401 or 426 calls `reset()`.
- App `run()` on 401 or 426 calls `reset()`.
- Session expiry calls `cancel()`, then logout, then `reset()`. `cancel()` already dispatches `vayu-stop`, which `ResearchPanel` handles with `cancelActive()`.
- Native restore failure calls `connect(false)` and `endSession()` before the paired UI is shown, so `ResearchPanel` is not mounted.

When `paired` becomes false, App returns the pairing screen. The command tab and `ResearchPanel` unmount. Cleanup abort then runs.

A research helper 401 notices `Pair again with your engine key.` and ends that wait. It does not itself call `reset()`. That completed 401 is not a leftover in-flight wait.

No product path in this inspection left a research, URL, or re-synthesize wait running after disconnect or a 401 `reset()`. No product code change was made. The native orb Stop mapping was not changed.

## Product-path observation

A temporary local observation script was used and then deleted. It was not committed.

Headless Edge on `9dffc11`, stubbed engine holds:

- Disconnect during a held research query reached the pairing screen. The query fetch aborted with `net::ERR_ABORTED`.
- Disconnect during a held URL read reached the pairing screen. The URL fetch aborted with `net::ERR_ABORTED`.
- Disconnect during a held re-synthesize reached the pairing screen. The sources fetch aborted with `net::ERR_ABORTED`.
- Refresh after `/tasks` returned 401, while a research query, URL read, or re-synthesize was held, reached the pairing screen. Each held research fetch aborted with `net::ERR_ABORTED`.
- Isolated `endSession()` without App `reset()`, while a research query was held, left the panel mounted and did not abort the query. After the hold was released, the late answer stayed hidden. That isolated call is not the product disconnect or 401 path.

`endSession()` itself does not abort `ResearchPanel` fetch. Product Disconnect and the observed 401 Refresh path unmount the panel, and cleanup aborts the wait.

This is a desktop Edge observation. The Tauri native window was not observed. This checkpoint does not claim a Tauri hide observation.

## Prior AT-306 finding

AT-306 remains unverified. On the earlier recovery head, `desktop/src/voice.ts` stops capture when `document.hidden` becomes true, and `listen()` refuses to start while hidden. An Edge forced-flag observation matched that source path. The Tauri native window was not observed, so this record does not claim that hiding the Tauri main window sets `document.hidden`. Native orb Stop mapping is assigned to the UI worker and was not changed here. Wake stays off.

## Agent B

In-flight server cancel remains blocked on the last observed Agent B head `bee594b`. Desktop abort stops this client's wait only. It does not cancel the provider, release the request lock, or prove server-side cancel. This continuation did not re-edit or re-open that Agent B work.

## What this continuation changed

- `internal/voice-module-checkpoint.md`: the disconnect and 401 research-wait inspection, the product-path observation, and the backlog below.
- No product code change.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. No physical microphone. Wake stayed off.

| Check | Result |
| --- | --- |
| Product disconnect and 401 Edge observation | Research query, URL read, and re-synthesize waits aborted after the pairing screen |
| `node desktop/voice_gates.mjs` | Not rerun. Product code was unchanged. |

Stand-in and stubbed research holds are not microphone evidence.

## Prioritized backlog

1. Keep wake off. Push-to-talk stays the only capture start.
2. AT-306 remains unverified. Do not treat the Edge forced-flag observation as native hide evidence.
3. Server-side research cancel during a provider wait remains blocked on Agent B: expose the in-flight id, store a cancellable record before the provider returns, and keep cancel reachable while the request lock is held.
4. Spoken English, Hindi, Telugu, and Hinglish dictation is unverified until a physical microphone run exists. Do not treat stand-in or file transcription as that evidence.
5. Live `speech_e2e.mjs` was not run on this continuation.
6. After Agent B exposes an in-flight research id, wire `ResearchPanel` to that id. Until then, keep client abort and late-result ignore only.
7. Native orb collapsed Stop mapping is assigned to the UI worker. This voice continuation did not change it.
8. `endSession()` still does not abort `ResearchPanel` fetch by itself. Product Disconnect and 401 `reset()` unmount the panel, and cleanup aborts. Do not treat the isolated `endSession()` observation as a product-path defect.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` in `C:\agent\worktrees\a-voice-be14` at the continuation commit that records this checkpoint. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B. Do not change the native orb Stop mapping.
