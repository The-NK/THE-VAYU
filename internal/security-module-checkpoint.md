# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed. No ledger row is marked verified.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Recovery head: `72b8ee6f56f95fcc1e308eef3b8bc832e36b2b11`
- Product change: none. The shared request path already fails closed after sign-out and discards a late body after a newer sign-in for `exportMemory()`, `getDiagnostics()`, `getProviders()`, `listRoutines()`, `getSecurityStatus()`, and `ownerListCredentials()`. An owner-credential engine error already redacts the session token and a 64-hex secret. The new `security_client.mjs` cases passed without a product edit.
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, desktop security test scripts, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `SettingsCenter.tsx`, `voice.ts`, `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Coverage added

Package S5 added client coverage for the remaining listed reads.

- After sign-out, `exportMemory()`, `getDiagnostics()`, `getProviders()`, `listRoutines()`, `getSecurityStatus()`, and `ownerListCredentials()` fail closed with 401 and do not call the engine.
- A late body from those reads after a newer sign-in is discarded as `AbortError`. The newer sign-in still reads its own data.
- An owner-credential engine error does not expose the session token or a 64-hex secret.

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, late logout, mixed-account `listed()`, native session-store serialization, `sessionAuthorization()`, later foreign-account lists, empty-history account binding, request-secret redaction, S3 device-list and permission coverage, and S4 memory, audit, reminder, and capability coverage.

## Tests

Runner: Windows. `VAYU_TESTER_KEY` was unset. Keys were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 25 passed, including the three new S5 cases |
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

- Recovery head `72b8ee6f56f95fcc1e308eef3b8bc832e36b2b11`.
- `98162014d74465fe38f0fcd6e29d2e8d6fe0ea92` — Cover export, diagnostics, provider, routine, security, and owner-credential reads after sign-out and a newer sign-in.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at coverage commit `98162014d74465fe38f0fcd6e29d2e8d6fe0ea92`, from recovery head `72b8ee6f56f95fcc1e308eef3b8bc832e36b2b11`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Run `node desktop/security_native.mjs` with Edge only if product code changes and port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
