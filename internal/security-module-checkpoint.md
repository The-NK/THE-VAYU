# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed. No ledger row is marked verified.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Inspected head: `d0e0953a0ffdde6cc0a37cb6888956001595566b`
- Product change: none. The shared request path already fails closed after sign-out and discards a late device-list or permission body after a newer sign-in. The new `security_client.mjs` cases passed without a product edit.
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, desktop security test scripts, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `SettingsCenter.tsx`, `ResearchPanel.tsx`, `voice.ts`, `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, `docs/ax-current.csv`, historical ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Coverage added

Package S3 added client coverage for device-list and permission reads.

- After sign-out, `listDevices()` and `listPermissions()` fail closed with 401 and do not call the engine.
- A device-list body that arrives after a newer sign-in is discarded as `AbortError`. The newer sign-in still reads its own devices.
- A permission-list body that arrives after a newer sign-in is discarded as `AbortError`. The newer sign-in still reads its own permissions.

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, late logout, mixed-account `listed()`, native session-store serialization, `sessionAuthorization()`, later foreign-account lists, empty-history account binding, and request-secret redaction.

## Tests

Runner: Windows. `VAYU_TESTER_KEY` was unset. Keys were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 19 passed, including the three new device-list and permission cases |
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

- Inspected head `d0e0953a0ffdde6cc0a37cb6888956001595566b`.
- `9a18c0c647c380c4c521915671f8543d6f3c22ea` — Cover device-list and permission reads after sign-out and a newer sign-in.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at coverage commit `9a18c0c647c380c4c521915671f8543d6f3c22ea`, inspected from `d0e0953a0ffdde6cc0a37cb6888956001595566b`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Run `node desktop/security_native.mjs` with `CHROME` set to Edge only if product code changes and port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
