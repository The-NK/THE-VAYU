# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Recovery head: `1f263e31b118ac31aa575897733a68c01244bc9d`
- Product commit: `d6a1c4f8cc38ae278482afc0f733f8f124e95092`
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, `desktop/pairing_lifecycle.mjs`, `desktop/boundaries.mjs`, new desktop security tests, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `native.ts`, `security_native.mjs`, `ResearchPanel.tsx`, `voice.ts`, `docs/ax-current.csv`, historical ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited. Presentation-mode masking there stays with the coordinator.
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, and single-account `listed()` / `answered()` switches from `60e7465`.

## Prioritized backlog

1. **P0 — Late logout clearing a newer sign-in.** Fixed in `vayuApi.logout()`: `endSession()` runs only if the sign-in epoch is unchanged.
2. **P0 — Mixed-account task list shown in full.** Fixed in `listed()`: a list that names more than one `account_id` keeps the current account only, or shows nothing when no account is held yet.
3. **P1 — Stream error and phase after the sign-in ends.** Fixed: `stream()` re-checks the epoch before throwing an engine error or applying a phase.
4. **P1 — Native `report()` retry.** Inspected. Epoch is checked and `desktopResult()` captures the current bearer in the same synchronous turn, so a later account cannot receive the previous job result. No change.
5. **P2 — App-owned late UI updates.** Worktree `App.tsx` at `1f263e3` still applies a finished `submit()` stream without a sign-in check, and `showTasks()` can rethrow after reset. The coordinator has uncommitted guards for both, plus presentation-mode masking. This worker did not edit `App.tsx`.
6. **P2 — `ResearchPanel.tsx` bypasses the session client.** Direct `fetch` can send `Authorization: Bearer ` when signed out, and it does not redact engine errors. Owned by the voice/research worker.
7. **P2 — Native host session store and permission prompts.** Unchanged. DPAPI and typing/click/close confirmation live in `desktop/src-tauri`.
8. **P2 — Live pairing and boundary scripts.** Blocked while `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are unset. Do not recover those keys from process memory.

## Defects fixed

- A logout `DELETE /pairing` that finishes after a newer `pair()` no longer calls `endSession()` on the new token.
- A logout error after the sign-in has already changed is dropped instead of surfacing on the next session.
- The first task list after sign-in no longer keeps two accounts when `account_id` values disagree.
- A later mixed list keeps only the account already held.
- A stream error or phase that arrives after disconnect is aborted instead of applied.

## Tests

Runner: Windows, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Disposable engine `http://127.0.0.1:8420` returned 200 and was not restarted. `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` were unset. Keys were not read from process memory and were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 10 passed |
| `node desktop/security_native.mjs` | 4 passed |
| `node desktop/session_state.mjs` | 17 passed |
| `desktop/pairing_lifecycle.mjs` | Not run. `VAYU_TESTER_KEY` is unset. |
| `desktop/boundaries.mjs` | Not run. `VAYU_PAIRING_KEY` is unset. Port 8080 is the coordinator serve, not this worktree. |

## Remaining defects and blockers

- App owner: keep the uncommitted `submit()` and `showTasks()` sign-in guards; this worktree still has the `1f263e3` App.
- Coordinator: presentation-mode masking in `App.tsx` and `native.ts` is uncommitted on the coordinator checkout and was not copied here.
- Research owner: route research calls through the session client, or apply the same fail-closed Authorization, epoch, and redaction rules.
- Windows owner: keep native permission prompts unchanged; typing, clicking, and closing still ask first.
- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment.
- Android device evidence, installed Stop certification, and Agent B research cancel remain outside this module.

## Commits

- `d6a1c4f8cc38ae278482afc0f733f8f124e95092` — Keep a newer sign-in after a late logout and hide mixed-account task lists.
- Prior security product commit on this history: `60e7465`.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at product commit `d6a1c4f8cc38ae278482afc0f733f8f124e95092`. Re-run `npm run typecheck`, `node desktop/security_client.mjs`, `node desktop/security_native.mjs`, and `node desktop/session_state.mjs` with `CHROME` set to Edge. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided for the disposable engine, run `desktop/pairing_lifecycle.mjs` and `desktop/boundaries.mjs` against a worktree client. Do not edit the coordinator checkout. Do not push, merge, or deploy.
