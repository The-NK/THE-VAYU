# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed. No ledger row is marked verified.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Inspected head: `f528890f9aa6300d76b549207272767ee9751e77`
- Product change: none. Inspection found no remaining hardware-independent defect in the owned files.
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, desktop security test scripts, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `SettingsCenter.tsx`, `ResearchPanel.tsx`, `voice.ts`, `docs/ax-current.csv`, historical ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Inspection

Package S2 rechecked owned-file isolation after account switch, permission revocation, and engine error, including device-list and permission reads after sign-out or a newer sign-in.

- After sign-out, `listDevices()` and `listPermissions()` fail closed with 401 and do not call the engine.
- A device-list or permission body that arrives after sign-out or a newer sign-in is discarded as `AbortError`. The newer sign-in still reads its own devices and permissions.
- A GET retry of `/devices` after the session changes does not use the next sign-in.
- Device-list and permission engine errors redact the current session token.
- Product Disconnect calls `reset()`, which ends the session, clears App permission state, and unmounts the paired UI, including Settings device lists. `ResearchPanel.tsx` unmount abort covers that product path. Isolated `endSession()` without unmount was not treated as a product defect.
- PC permission revocation still stops native work. Account switch still drops the previous account history. Pairing keys stay off the page after connect.
- `SettingsCenter.tsx` is outside this worker's edit scope. Its device-list read is aborted by the session client if the reply is late, and the settings view unmounts on product Disconnect.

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
| `node desktop/security_client.mjs` | 16 passed |
| `desktop/security_native.mjs` | 5 passed. Port 5173 was free. `CHROME` was Edge. |
| `desktop/pairing_lifecycle.mjs` | Not run. `VAYU_TESTER_KEY` is unset. |
| `desktop/boundaries.mjs` | Not run. `VAYU_PAIRING_KEY` is unset. |

## Remaining defects and blockers

- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment. Do not recover those keys from process memory.
- Native permission prompts stay unchanged in `desktop/src-tauri`: typing, clicking, and closing still ask first.
- Agent B research cancel remains outside this module. Client abort and late-result ignore stay in place until B exposes the in-flight id.
- Android device evidence and installed Stop certification remain outside this module.
- Hardware blockers recorded in `internal/agent-a-module-backlog.md` were not re-probed.

## Commits

- Inspected head `f528890f9aa6300d76b549207272767ee9751e77`.
- `83a7bc1c08624b0bd3b2433b15118d2e96a43e16` — Record the S2 security inspection with no product change.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at checkpoint commit `83a7bc1c08624b0bd3b2433b15118d2e96a43e16`, inspected from `f528890f9aa6300d76b549207272767ee9751e77`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Re-run `node desktop/security_native.mjs` with `CHROME` set to Edge only when port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
