# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Recovery head: `7e5e144b134485d1defdf10fc3a0f05ff929ac46`
- Product commit: `0b8cfd57197b3c9a560072f02e857a973a776ae8`
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, `desktop/pairing_lifecycle.mjs`, `desktop/boundaries.mjs`, new desktop security tests, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `ResearchPanel.tsx`, `voice.ts`, `security_native.mjs`, `docs/ax-current.csv`, historical ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, late logout, mixed-account `listed()`, native session-store serialization, and `sessionAuthorization()`.
- `ResearchPanel.tsx` now calls `sessionAuthorization()`. App sign-in guards and presentation-mode masking are already on this recovery head.

## Prioritized backlog

1. **P0 — Later task list from another account replaced the held list.** Fixed in `listed()`: if a sign-in already holds an account, a later list that names a different account is ignored.
2. **P1 — `ResearchPanel.tsx` fetch is not aborted by `endSession()`.** The research helper now fails closed on Authorization and discards a late body by epoch. It still does not attach the session abort signal. Owned by the voice worker.
3. **P2 — Inspector dump of `tasks[0]` is not masked in presentation mode.** App-owned. This worker did not edit `App.tsx`.
4. **P2 — Native host permission prompts.** Unchanged. Typing, clicking, and closing still ask first in `desktop/src-tauri`.
5. **P2 — Live pairing and boundary scripts.** Blocked while `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are unset. Do not recover those keys from process memory.

## Defects fixed

- After sign-in has bound `listed()` to one account, a later homogeneous list from another account no longer replaces the held tasks.
- The floating control and Inspector therefore cannot pick up another account's task from that later list.

## Tests

Runner: Windows. `VAYU_TESTER_KEY` was unset. Keys were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 14 passed |
| `desktop/session_state.mjs` | Not run. Port 5173 was already in use by another `session_state.mjs`. |
| `desktop/security_native.mjs` | Not run this turn. |
| `desktop/pairing_lifecycle.mjs` | Not run. `VAYU_TESTER_KEY` is unset. |
| `desktop/boundaries.mjs` | Not run. `VAYU_PAIRING_KEY` is unset. |

## Remaining defects and blockers

- Voice owner: attach the session abort to research `fetch`, so disconnect cancels the in-flight engine call.
- App owner: presentation-mode masking still leaves the Inspector JSON dump of the latest task visible.
- Windows owner: keep native permission prompts unchanged; typing, clicking, and closing still ask first.
- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment.
- Android device evidence, installed Stop certification, and Agent B research cancel remain outside this module.

## Commits

- `0b8cfd57197b3c9a560072f02e857a973a776ae8` — Ignore a later task list that names a different account.
- Prior integrated security product commit: native session-store serialization and `sessionAuthorization()`.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at product commit `0b8cfd57197b3c9a560072f02e857a973a776ae8`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Re-run `node desktop/session_state.mjs` with `CHROME` set to Edge only when port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
