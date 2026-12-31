# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Recovery head: `9dffc11a631fd7efd2fec3cf5999cda58e4c99ea`
- Product commit: `608766b4ceb582b186a884df147362b7ceed3984`
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, `desktop/pairing_lifecycle.mjs`, `desktop/boundaries.mjs`, new desktop security tests, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `ResearchPanel.tsx`, `voice.ts`, `security_native.mjs`, `docs/ax-current.csv`, historical ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, late logout, mixed-account `listed()`, native session-store serialization, `sessionAuthorization()`, and later foreign-account lists after an account is already held.

## Prioritized backlog

1. **P0 — Empty or unlabeled history could bind a later foreign account.** Fixed in owned `session.ts` and `client.ts`: after `/session/me`, `listed()` and `answered()` keep the signed-in account even when the first list is empty or unlabeled.
2. **P0 — Owner reauth and vault writes could echo a non-hex secret.** Fixed in `client.ts`: request errors now redact the pairing key or credential secret that was just sent.
3. **P1 — `ResearchPanel.tsx` fetch is not aborted by `endSession()`.** Assigned to the voice worker. This worker did not edit `ResearchPanel.tsx` or `voice.ts`.
4. **P2 — Native orb Stop mapping is App-owned.** Assigned to the UI worker. This worker did not edit `App.tsx`.
5. **P2 — Inspector dump of `tasks[0]` is not masked in presentation mode.** Assigned to the UI worker. This worker did not edit `App.tsx`.
6. **P2 — Native host permission prompts.** Unchanged. Typing, clicking, and closing still ask first in `desktop/src-tauri`.
7. **P2 — Live pairing and boundary scripts.** Blocked while `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are unset. Do not recover those keys from process memory.

## Defects fixed

- After `/session/me` binds the signed-in account, an empty or unlabeled first task list no longer lets a later list or answer from another account become history.
- The current account's first named tasks still appear after an empty history.
- Owner reauth, credential add, and credential rotate errors redact the secret sent in that request, including pairing keys and vault secrets that are not 64-hex.

## Tests

Runner: Windows. `VAYU_TESTER_KEY` was unset. Keys were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 16 passed |
| `desktop/security_native.mjs` | Not run. Port 5173 was already in use. |
| `desktop/session_state.mjs` | Not run. |
| `desktop/pairing_lifecycle.mjs` | Not run. `VAYU_TESTER_KEY` is unset. |
| `desktop/boundaries.mjs` | Not run. `VAYU_PAIRING_KEY` is unset. |

## Remaining defects and blockers

- Voice owner: attach the session abort to research `fetch`, so disconnect cancels the in-flight engine call.
- UI owner: native orb Stop mapping, and presentation-mode masking still leaves the Inspector JSON dump of the latest task visible.
- Windows owner: keep native permission prompts unchanged; typing, clicking, and closing still ask first.
- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment.
- Android device evidence, installed Stop certification, and Agent B research cancel remain outside this module.

## Commits

- `608766b4ceb582b186a884df147362b7ceed3984` — Bind empty task history to the signed-in account and redact request secrets.
- Prior integrated security product commit: ignore a later task list that names a different account, on recovery head `9dffc11a631fd7efd2fec3cf5999cda58e4c99ea`.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at product commit `608766b4ceb582b186a884df147362b7ceed3984`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Re-run `node desktop/security_native.mjs` with `CHROME` set to Edge only when port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
