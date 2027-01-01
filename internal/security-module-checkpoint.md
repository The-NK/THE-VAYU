# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed. No ledger row is marked verified.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Recovery head: `b5dbb054722881db5c6ea36ec81102dad7ba301d`
- Product change: none. The shared request path already fails closed after sign-out and discards a late body after a newer sign-in for `ownerAddCredential()`, `ownerRotateCredential()`, and `ownerReauth()`. `stream()` already fails closed after sign-out, and a late stream result already cannot become the next sign-in's task. The new `security_client.mjs` cases passed without a product edit. Existing owner add and rotate redaction cases stayed.
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, desktop security test scripts, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `SettingsCenter.tsx`, `voice.ts`, `ResearchPanel.tsx`, `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- Research cancel: this coverage does not post a research cancel from the research panel and does not claim server-side cancel. Agent B still returns the research id only when the query finishes.
- No push, merge, or deploy

## Coverage added

Package S10 added client coverage for the remaining listed owner mutations and stream.

- After sign-out, `ownerAddCredential()`, `ownerRotateCredential()`, `ownerReauth()`, and `stream()` fail closed with 401 and do not call the engine.
- A late body from those owner mutations after a newer sign-in is discarded as `AbortError`. The newer sign-in still completes its own call.
- A late stream result does not become the next sign-in's task. The next sign-in still receives its own stream task.

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, late logout, mixed-account `listed()`, native session-store serialization, `sessionAuthorization()`, later foreign-account lists, empty-history account binding, request-secret redaction, S3 through S9 client coverage.

## Tests

Runner: Windows. `VAYU_TESTER_KEY` was unset. Keys were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 40 passed, including the three new S10 cases |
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

- Recovery head `b5dbb054722881db5c6ea36ec81102dad7ba301d`.
- `6a01e7e2547bd604f4e99aebb77ad69e403ebd41` — Cover owner add, rotate, reauth, and stream after sign-out and a newer sign-in.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at coverage commit `6a01e7e2547bd604f4e99aebb77ad69e403ebd41`, from recovery head `b5dbb054722881db5c6ea36ec81102dad7ba301d`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Run `node desktop/security_native.mjs` with Edge only if product code changes and port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
