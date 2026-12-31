# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Base commit: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
- Product commit: `78d463c7f9be9c73b359fe6dfc6b91a124527a29`
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, `desktop/pairing_lifecycle.mjs`, `desktop/boundaries.mjs`, new desktop security tests, and this checkpoint
- Untouched: `desktop/src-tauri`, android, backend, `App.tsx`, `ResearchPanel.tsx`, `voice.ts`, `docs/ax-current.csv`, historical ledgers, Agent B
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.

## Prioritized backlog

1. **P0 — Stale sign-in after disconnect.** Fixed in the client: `pair()` keeps the new token only if the session epoch is unchanged.
2. **P0 — Late API answers after session end.** Fixed: replies, streams and transcriptions are discarded when the epoch changes. GET retries stay on the sign-in that started them.
3. **P0 — PC jobs after disconnect or account switch.** Fixed: poll, run and result reporting stop when the sign-in epoch or paired state changes. Cleanup calls native Stop.
4. **P1 — Permission revocation during PC work.** Fixed on the client poll path: lost `desktop.control` stops native work and turns PC control off.
5. **P1 — Empty or overridden Authorization.** Fixed: requests without a credential fail closed. The session `Authorization` header is applied after caller headers.
6. **P1 — Secret leakage in errors.** Fixed: engine error text redacts bearer values, the current credential, and 64-character hex secrets.
7. **P1 — Account isolation in task history.** Fixed in `listed()` / `answered()` when tasks carry `account_id`.
8. **P2 — Orb actions while unpaired.** Fixed in `useNativeOrb`: actions other than `ready` are dropped while the view is unpaired.
9. **P2 — App-owned late UI updates.** Still open. `showTasks()`, `load()`, and `refreshSession()` in `App.tsx` can apply a late reply after reset. Client abort and epoch checks reduce this. Full sign-in generation belongs to the App owner.
10. **P2 — Native host session store and permission prompts.** Unchanged. DPAPI and typing/click/close confirmation live in `desktop/src-tauri`, owned by the Windows worker.

## Defects fixed

- A `/pair` reply that finished after disconnect no longer restores the bearer.
- An older pairing reply can no longer overwrite a newer session token.
- API bodies that become readable after `endSession()` are rejected as aborted work, not applied to the next sign-in.
- A failed GET is not retried with the next account's credential.
- PC jobs claimed by an ended sign-in are not run or reported to a later account.
- Revoking PC permission stops in-flight native work from this client path.
- Signed-out callers no longer send `Authorization: Bearer `.
- Engine errors shown to the UI no longer echo bearer tokens or pairing-shaped secrets.
- Task lists from another `account_id` do not stay in the current work list.

## Tests

Runner: Windows, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Disposable engine `http://127.0.0.1:8420` was up and was not restarted. Client `http://127.0.0.1:8080` was up and still serves the coordinator build, so live UI scripts would not exercise this worktree.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `desktop/security_client.mjs` | 8 passed |
| `desktop/security_native.mjs` | 4 passed |
| `desktop/session_state.mjs` | 17 passed |
| `desktop/pairing_lifecycle.mjs` | Not run to completion. `VAYU_TESTER_KEY` is unset. The script now also asserts the pairing key is gone from the page after Connect. |
| `desktop/boundaries.mjs` | Not run to completion. `VAYU_PAIRING_KEY` is unset. The script now also asserts the pairing key is gone from the page after Disconnect. |

Keys were not read from the engine process and were not printed.

## Remaining defects and blockers

- App owner: add sign-in generation to `showTasks()`, `load()`, and `refreshSession()` so a late reply cannot rewrite UI state after reset.
- Windows owner: keep native permission prompts unchanged; typing, clicking, and closing still ask first.
- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment. Do not recover those keys from process memory.
- Port 8080 is the coordinator production-style serve of an older build. Rebuild and serve this worktree only when an owner asks; this run did not restart or reconfigure it.
- Android device evidence, installed Stop certification, and Agent B research cancel remain outside this module.

## Commits

- `78d463c7f9be9c73b359fe6dfc6b91a124527a29` — Reject stale desktop sessions, isolate accounts, and redact client secrets.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at product commit `78d463c7f9be9c73b359fe6dfc6b91a124527a29`. Re-run `npm run typecheck`, `node desktop/security_client.mjs`, `node desktop/security_native.mjs`, and `node desktop/session_state.mjs` with `CHROME` set to Edge. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided for the disposable engine, run `desktop/pairing_lifecycle.mjs` and `desktop/boundaries.mjs` against a worktree client, not by restarting the current 8420/8080 processes. Do not push, merge, or deploy.
