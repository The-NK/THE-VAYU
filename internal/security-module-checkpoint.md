# Security module checkpoint

Release stays **NOT READY**. This file is the Agent A security worker record. Historical ledgers were not changed. No ledger row is marked verified.

- Branch: `cursor/native-security-permissions-be14`
- Worktree: `C:\agent\worktrees\a-security-be14`
- Inspected head: `7a679434b4cb24ef3bbb0f069ca65c0641757ad5`
- Product change: none. Inspection found no remaining hardware-independent defect in the owned files.
- Ownership: `desktop/src/api/**`, `desktop/src/native.ts`, `desktop/src/session.ts`, desktop security test scripts, and this checkpoint
- Untouched this turn: `desktop/src-tauri`, android, backend, `App.tsx`, `ResearchPanel.tsx`, `voice.ts`, `docs/ax-current.csv`, historical ledgers, Agent B
- Coordinator checkout `C:\agent\repos\THE-VAYU` was not edited
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking, and closing still ask first
- No push, merge, or deploy

## Inspection

Package S1 rechecked stale session replies, account isolation, permission revocation, and secret redaction on the inspected head.

- Late `/pair`, `/session/me`, task-list, stream, and transcribe replies after disconnect or a newer sign-in are discarded. Requests after disconnect fail closed and do not call the engine. A late logout cannot clear a newer sign-in.
- `listed()` and `answered()` keep the signed-in account after `/session/me`, including after an empty or unlabeled first list. Mixed-account lists and later foreign-account lists stay out of history. Pair and restore both call `/session/me` before the first task list.
- PC poll, run, and report stay bound to the sign-in epoch. A poll that reports `permitted: false` stops native work and turns PC control off. Unpairing also disables PC control.
- Engine errors redact Bearer tokens, the current session token, 64-hex secrets, the pairing key used for `/pair` or owner reauth, and vault secrets sent on credential add or rotate.
- Product Disconnect unmounts the paired UI, including `ResearchPanel.tsx`. The panel abort on unmount covers that product path. Isolated `endSession()` without unmount was not treated as a product defect.
- Native orb Stop mapping and Inspector presentation masking are already present on this head in App-owned files. This worker did not edit those files.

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
| `desktop/security_native.mjs` | 5 passed. Port 5173 had no listener. `CHROME` was Edge. |
| `desktop/pairing_lifecycle.mjs` | Not run. `VAYU_TESTER_KEY` is unset. |
| `desktop/boundaries.mjs` | Not run. `VAYU_PAIRING_KEY` is unset. |

## Remaining defects and blockers

- Live `pairing_lifecycle.mjs` and `boundaries.mjs` need the disposable tester and pairing keys in the environment. Do not recover those keys from process memory.
- Native permission prompts stay unchanged in `desktop/src-tauri`: typing, clicking, and closing still ask first.
- Agent B research cancel remains outside this module. Client abort and late-result ignore stay in place until B exposes the in-flight id.
- Android device evidence and installed Stop certification remain outside this module.
- Hardware blockers recorded in `internal/agent-a-module-backlog.md` were not re-probed.

## Commits

- Inspected head `7a679434b4cb24ef3bbb0f069ca65c0641757ad5` already contains the empty-history and secret-redaction repairs.
- `61a61f5ef10f3a43946e35cfeefe6ba305b2d226` — Record the S1 security inspection with no product change.

## Resume action

Stay on `cursor/native-security-permissions-be14` in `C:\agent\worktrees\a-security-be14` at checkpoint commit `61a61f5ef10f3a43946e35cfeefe6ba305b2d226`, inspected from `7a679434b4cb24ef3bbb0f069ca65c0641757ad5`. Re-run `npm run typecheck` and `node desktop/security_client.mjs`. Re-run `node desktop/security_native.mjs` with `CHROME` set to Edge only when port 5173 is free. If `VAYU_TESTER_KEY` and `VAYU_PAIRING_KEY` are later provided, run the live pairing and boundary scripts against a worktree client. Do not push, merge, or deploy.
