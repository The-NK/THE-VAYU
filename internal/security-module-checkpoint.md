# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed. No ledger row is marked verified.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Recovery head: `96935c53b78ef74c109ba0f08666436acff491aa`
- Product change: none. After S12, `pair()` validates the pairing key and the returned token before `endSession()`. A failed pair request after a live session, including a network error and a non-success engine reply, already leaves the previous token, account, and conversation. A valid pair path still replaces the session. The new `security_client.mjs` case passed without a product edit.
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, desktop security test scripts, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `SettingsCenter.tsx`, `voice.ts`, `ResearchPanel.tsx`, `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, ledgers, Agent B, Agent C evidence
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- Research cancel: this coverage does not post a research cancel from the research panel and does not claim server-side cancel. Agent B still returns the research id only when the query finishes.
- No push, merge, or deploy

## Coverage added

Package S13 added client coverage for a failed pair request after a live session.

- A network error during `pair()` leaves the previous token, account, and conversation.
- A non-success engine reply during `pair()` leaves the previous token, account, and conversation.
- A valid pair path still replaces the session.

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, late logout, mixed-account `listed()`, native session-store serialization, `sessionAuthorization()`, later foreign-account lists, empty-history account binding, request-secret redaction, S3 through S12 client coverage, S11 pairing-key validation before `endSession()`, and S12 returned-token validation before `endSession()`.

## Tests

Runner: Windows. `VAYU_TESTER_KEY` was unset. Keys were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 45 passed, including the new S13 case |
| `desktop/security_native.mjs` | Not run. Product code did not change. |
| `desktop/pairing_lifecycle.mjs` | Not run. `VAYU_TESTER_KEY` is unset. |
| `desktop/boundaries.mjs` | Not run. `VAYU_PAIRING_KEY` is unset. |

## Remaining defects and blockers

- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment. Do not recover those keys from process memory.
- Native permission prompts stay unchanged in `desktop/src-tauri`: typing, clicking, and closing still ask first.
- Agent B research cancel remains outside this module. Client abort and late-result ignore stay in place until B exposes the in-flight id.
- Android device evidence and installed Stop certification remain outside this module.
- Hardware blockers recorded in `internal/agent-a-module-backlog.md` were not re-probed.

## Commits

- Recovery head `96935c53b78ef74c109ba0f08666436acff491aa`.
- `685fceb8a2cb10f00be70f80a19ed3c13eff39e4` — Cover a failed pair request after a live session.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at coverage commit `685fceb8a2cb10f00be70f80a19ed3c13eff39e4`, from recovery head `96935c53b78ef74c109ba0f08666436acff491aa`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Run `node desktop/security_native.mjs` with Edge only if product code changes and port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.

Coordinator continuation S14: inspection found no remaining fail-closed gap that needed new coverage. No product change. Typecheck passed. `security_client.mjs` passed 45. `security_native.mjs` was not rerun. Keys were not printed.
