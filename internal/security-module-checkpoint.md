# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed. No ledger row is marked verified.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Inspected head: `cd96abed03911d93b91b2c1cb1fcd06f89fa831e`
- Product change: none. Inspection found no remaining hardware-independent defect on the memory, audit, reminder, or capability paths. The shared request path already fails closed after sign-out, discards a late body after a newer sign-in, and redacts the session token from those engine errors. New `security_client.mjs` cases passed without a product edit.
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, desktop security test scripts, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `SettingsCenter.tsx`, `ResearchPanel.tsx`, `voice.ts`, `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, `docs/ax-current.csv`, historical ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Inspection

Package S4 rechecked owned-file paths that S3 did not cover: `getMemory()`, `listAudit()`, `listReminders()`, and `getCapabilities()`.

- After sign-out, those reads fail closed with 401 and do not call the engine.
- A memory, audit, reminder, or capability body that arrives after a newer sign-in is discarded as `AbortError`. The newer sign-in still reads its own data.
- Engine errors on those reads redact the current session token.
- Current `security_client.mjs` cases did not already lock those four reads, so coverage was added.

## Coverage added

- Memory, audit, reminder, and capability reads after sign-out fail closed and do not call the engine.
- Late memory, audit, reminder, and capability bodies after a newer sign-in are discarded.
- Engine errors on those reads redact the session token.

## Completed repairs not redone

- Pairing links with extra fields are rejected.
- DPAPI session resume does not save the pairing key. Disconnect clears the saved session.
- Engine origin allowlist includes `https://tauri.localhost`.
- Stale `/pair` replies, late API bodies, GET retries, empty Authorization, secret redaction, PC poll/run/report epoch checks, late logout, mixed-account `listed()`, native session-store serialization, `sessionAuthorization()`, later foreign-account lists, empty-history account binding, request-secret redaction, and S3 device-list and permission coverage.

## Tests

Runner: Windows. `VAYU_TESTER_KEY` was unset. Keys were not printed.

| Check | Result |
| --- | --- |
| `npm run typecheck` | Passed |
| `node desktop/security_client.mjs` | 22 passed, including the three new memory, audit, reminder, and capability cases |
| `desktop/security_native.mjs` | Not run. Port 5173 became busy. The other process was not killed. |
| `desktop/pairing_lifecycle.mjs` | Not run. `VAYU_TESTER_KEY` is unset. |
| `desktop/boundaries.mjs` | Not run. `VAYU_PAIRING_KEY` is unset. |

## Remaining defects and blockers

- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment. Do not recover those keys from process memory.
- Native permission prompts stay unchanged in `desktop/src-tauri`: typing, clicking, and closing still ask first.
- Agent B research cancel remains outside this module. Client abort and late-result ignore stay in place until B exposes the in-flight id.
- Android device evidence and installed Stop certification remain outside this module.
- Hardware blockers recorded in `internal/agent-a-module-backlog.md` were not re-probed.

## Commits

- Inspected head `cd96abed03911d93b91b2c1cb1fcd06f89fa831e`.
- `84bd51743975ae17165ca3ab756e47c634d53c38` — Cover memory, audit, reminder, and capability reads after sign-out and a newer sign-in.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at coverage commit `84bd51743975ae17165ca3ab756e47c634d53c38`, inspected from `cd96abed03911d93b91b2c1cb1fcd06f89fa831e`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Re-run `node desktop/security_native.mjs` with `CHROME` set to Edge only when port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
