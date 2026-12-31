# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Recovery head: `6be924fdbd330987e616842808b9b04af9763725`
- Product commit: `19f6cad47e302eefceff492c5fff2d85f8114275`
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, `desktop/pairing_lifecycle.mjs`, `desktop/boundaries.mjs`, new desktop security tests, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `ResearchPanel.tsx`, `voice.ts`, `security_native.mjs`, `docs/ax-current.csv`, historical ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization in `client.ts`, secret redaction, PC poll/run/report epoch checks, late logout, and mixed-account `listed()` from earlier security commits.
- App sign-in guards and presentation-mode masking are already on `6be924f`.

## Prioritized backlog

1. **P0 — Late native session clear or save after disconnect.** Fixed in `native.ts`: session load, save, and clear are serialized. A save whose token is no longer the live session is dropped, and a save that finishes after the epoch changes clears the store.
2. **P1 — Shared fail-closed Authorization helper.** Added `sessionAuthorization()` in `client.ts`. It throws 401 when signed out and never returns `Bearer `. The voice worker should call it from `ResearchPanel.tsx`, which still builds `Authorization: Bearer ` with `sessionToken()`.
3. **P1 — `pair()` and `stream()` late epoch.** Rechecked. A late pair body cannot replace a newer token. A stream chunk after disconnect is aborted. No further change.
4. **P2 — `ResearchPanel.tsx` still bypasses the session client.** Direct `fetch` does not abort on `endSession()`, does not re-check the epoch, and does not redact engine errors. Owned by the voice worker. Do not edit that file from this module.
5. **P2 — Native host permission prompts.** Unchanged. Typing, clicking, and closing still ask first in `desktop/src-tauri`.
6. **P2 — Live pairing and boundary scripts.** Blocked while `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are unset. Do not recover those keys from process memory.

## Defects fixed

- A disconnect `session_clear` that finishes after the next `session_save` no longer deletes the newer DPAPI token.
- A `session_save` that finishes after disconnect no longer restores the signed-out token.
- Callers can obtain a fail-closed `Authorization` value without sending an empty Bearer header.

## Tests

Runner: Windows, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. `VAYU_TESTER_KEY` was unset. Keys were not printed. `session_state.mjs` was not run this turn.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 13 passed |
| `node desktop/security_native.mjs` | First run: 4 passed, 1 failed (`page.goto` timeout on `http://127.0.0.1:5173/`). Rerun after 5173 was free: 5 passed |
| `desktop/pairing_lifecycle.mjs` | Not run. `VAYU_TESTER_KEY` is unset. |
| `desktop/boundaries.mjs` | Not run. `VAYU_PAIRING_KEY` is unset. |
| `desktop/session_state.mjs` | Not run this turn. |

## Remaining defects and blockers

- Voice owner: call `sessionAuthorization()` from `ResearchPanel.tsx` instead of `sessionToken()`, and apply the same epoch and redaction rules as `client.ts`.
- Windows owner: keep native permission prompts unchanged; typing, clicking, and closing still ask first.
- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment.
- Android device evidence, installed Stop certification, and Agent B research cancel remain outside this module.

## Commits

- `19f6cad47e302eefceff492c5fff2d85f8114275` — Serialize native session store writes and add a fail-closed Authorization helper.
- Prior integrated security product commit: late logout and mixed-account lists.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at product commit `19f6cad47e302eefceff492c5fff2d85f8114275`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Re-run `node desktop/security_native.mjs` with `CHROME` set to Edge when port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
