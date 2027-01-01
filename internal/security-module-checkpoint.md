# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed. No ledger row is marked verified.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Recovery head: `ef347ad1dc82a3535f8d880bc0db718e24c7ceae`
- Product change: yes. `pair()` still rejects a bad pairing key before any session change. After the pairing reply arrives, `pair()` now validates the returned token with `takeToken()` before `endSession()`. If that token is empty, contains whitespace, or is longer than 256 characters, `pair()` throws and leaves the live bearer, account, conversation, generation, and in-flight requests unchanged. A valid returned token still ends the previous session and adopts the new one. A pair started with no live session stays signed out when the returned token is rejected.
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, desktop security test scripts, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `SettingsCenter.tsx`, `voice.ts`, `ResearchPanel.tsx`, `desktop/src/native.ts`, `desktop/src/session.ts`, ledgers, Agent B, Agent C evidence
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- Research cancel: this coverage does not post a research cancel from the research panel and does not claim server-side cancel. Agent B still returns the research id only when the query finishes.
- No push, merge, or deploy

## Coverage added

Package S12 added client coverage for a rejected engine pairing token.

- After a live `adoptSession()`, a pair reply with an empty, whitespace, or overlong token is rejected.
- The previous token, account, conversation, generation, and an in-flight task list remain.
- A pair started with no live session stays signed out when the returned token is rejected.
- A valid pair path still replaces the session.

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, late logout, mixed-account `listed()`, native session-store serialization, `sessionAuthorization()`, later foreign-account lists, empty-history account binding, request-secret redaction, S3 through S11 client coverage, and S11 pairing-key validation before `endSession()`.

## Tests

Runner: Windows. `VAYU_TESTER_KEY` was unset. Keys were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 44 passed, including the new S12 case |
| `desktop/security_native.mjs` | Not run. Product code changed, but port 5173 was in use. |
| `desktop/pairing_lifecycle.mjs` | Not run. `VAYU_TESTER_KEY` is unset. |
| `desktop/boundaries.mjs` | Not run. `VAYU_PAIRING_KEY` is unset. |

## Remaining defects and blockers

- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment. Do not recover those keys from process memory.
- Native permission prompts stay unchanged in `desktop/src-tauri`: typing, clicking, and closing still ask first.
- Agent B research cancel remains outside this module. Client abort and late-result ignore stay in place until B exposes the in-flight id.
- Android device evidence and installed Stop certification remain outside this module.
- Hardware blockers recorded in `internal/agent-a-module-backlog.md` were not re-probed.

## Commits

- Recovery head `ef347ad1dc82a3535f8d880bc0db718e24c7ceae`.
- `ec33227793877d70cc0b6f290e7f1f047f287ece` — Reject a bad returned pairing token before pair() ends the live session.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at commit `ec33227793877d70cc0b6f290e7f1f047f287ece`, from recovery head `ef347ad1dc82a3535f8d880bc0db718e24c7ceae`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Run `node desktop/security_native.mjs` with Edge only if port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
