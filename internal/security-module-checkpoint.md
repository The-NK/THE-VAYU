# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed. No ledger row is marked verified.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Recovery head: `1ccbe2dbd6cbdf7215c13d19cb7d310327a384b3`
- Product change: none. The shared request path already fails closed after sign-out and discards a late body after a newer sign-in for `toggleRoutine()`, `updateReminder()`, `deleteReminder()`, `desktopPoll()`, `desktopResult()`, `setMemoryEnabled()`, `clear()`, `revokeDevice()`, `checkProvider()`, `ownerSetCredentialStatus()`, `ownerDeleteCredential()`, `ownerToggleModel()`, `ownerUpdateBudget()`, `ownerGetCatalog()`, `ownerGetUsage()`, and `ownerGetAudit()`. An owner mutation error already redacts a secret just sent. The new `security_client.mjs` cases passed without a product edit.
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, desktop security test scripts, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `SettingsCenter.tsx`, `voice.ts`, `ResearchPanel.tsx`, `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Coverage added

Package S7 added client coverage for the remaining listed mutations and owner calls.

- After sign-out, `toggleRoutine()`, `updateReminder()`, `deleteReminder()`, `desktopPoll()`, `desktopResult()`, `setMemoryEnabled()`, `clear()`, `revokeDevice()`, and `checkProvider()` fail closed with 401 and do not call the engine.
- A late body from those calls after a newer sign-in is discarded as `AbortError`. The newer sign-in still completes its own call.
- After sign-out, `ownerSetCredentialStatus()`, `ownerDeleteCredential()`, `ownerToggleModel()`, `ownerUpdateBudget()`, `ownerGetCatalog()`, `ownerGetUsage()`, and `ownerGetAudit()` fail closed with 401 and do not call the engine.
- A late body from those owner calls after a newer sign-in is discarded as `AbortError`.
- An owner mutation error does not expose a secret just sent.

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, late logout, mixed-account `listed()`, native session-store serialization, `sessionAuthorization()`, later foreign-account lists, empty-history account binding, request-secret redaction, S3 device-list and permission coverage, S4 memory, audit, reminder, and capability coverage, S5 export, diagnostics, provider, routine, security-status, and owner-credential coverage, and S6 preference, forget, wipe, reminder, permission, and audit-reverse coverage.

## Tests

Runner: Windows. `VAYU_TESTER_KEY` was unset. Keys were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 32 passed, including the five new S7 cases |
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

- Recovery head `1ccbe2dbd6cbdf7215c13d19cb7d310327a384b3`.
- `64384f3317a056e3af7d3adb9220c2699036da9d` — Cover remaining routine, reminder, desktop, memory, device, provider, and owner calls after sign-out and a newer sign-in.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at coverage commit `64384f3317a056e3af7d3adb9220c2699036da9d`, from recovery head `1ccbe2dbd6cbdf7215c13d19cb7d310327a384b3`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Run `node desktop/security_native.mjs` with Edge only if product code changes and port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
