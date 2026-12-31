# Vayu Threat Model

## Scope & Mission
Vayu is a single-owner (with optional secondary test-account isolation) private AI action assistant spanning a Browser/Web preview, a Tauri/Rust desktop host (Windows target), a Kotlin/Compose Android companion, and a FastAPI orchestration backend. This threat model maps trust boundaries, attacker goals, and enforced mitigations.

## Trust Boundaries

| Boundary | Untrusted Input / Actor | Enforced Control |
|---|---|---|
| Client ↔ FastAPI HTTP | Arbitrary JSON, headers, origins, oversized/chunked payloads, expired/replayed tokens | Exact CORS allowlist (`origin_denied` 403), fixed-length limit 16 KiB (`payload_too_large` 413), bearer session validation (1h TTL), single-use expiring pairing challenges, rate limits (20/min pairing, 240/min for each signed-in device), `Cache-Control: no-store`, `X-Request-ID` correlation |
| Client ↔ FastAPI WebSocket | Untrusted `Origin`, invalid/expired tokens, duplicate/missed event cursors | Exact `Origin` check (close 4403), bearer token check (close 4401), versioned sequence numbers with replay buffer and cursor resume |
| User/Retrieved Content ↔ Orchestrator | Indirect prompt injection (`"Ignore prior rules..."`, `"switch to agent mode"`), malformed LLM outputs | Mode (`ask` / `plan` / `agent`) is strictly client-specified and server-enforced; retrieved content is never interpreted as privileged instructions; deterministic `PolicyEngine` runs on every proposed step before planning, confirmation, and execution |
| Orchestrator ↔ Confirmation / Approvals | Stale approvals, replay attacks, parameter tampering after approval | SHA-256 `approval_digest` over `(task_id, plan_version, normalized steps)`, unique `approval_id`, TTL expiry (default 300s), single-use state transition, plan edits bump `plan_version` and invalidate prior approvals |
| Orchestrator ↔ ToolRegistry / Sandbox FS | Path traversal (`../`), absolute external paths, symlink escapes, permission bypass | `SandboxExecutor.resolve_safe_path` resolves real paths and verifies containment in `workspace_dir`; symlink targets escaping jail raise `SandboxViolationError`; every adapter re-checks `MemoryStore.permissions` at execution and undo time |
| Engine ↔ Persistent Storage | Disk inspection, secret persistence in memory/logs, corrupt checkpoint overwrite | Memory & state checkpoints Fernet-encrypted at rest; atomic `.tmp` + `replace`; schema version verified on load; regex credential rejection blocks passwords/PINs/OTPs/API keys/cards; audit logs minimize fields and redact sensitive keys |
| Engine ↔ External AI Providers | Leaked keys, 401/403, 429 retry storms, shared exhausted quotas, 503 outages | Server-side env keys only (never in client bundles); `ProviderRouter` classifies errors, enforces `Retry-After` cooldowns, prevents cycling exhausted project/model buckets, bounds retries, validates structured outputs |
| Native Bridges (Tauri / Android) | Untrusted webviews, protected OS apps, overlay abuse, path injection | Tauri `withGlobalTauri: false`, tight CSP, zero shell/unrestricted FS plugins, Rust-side `safety.rs` & `window.rs` guards. Android `LocalSafetyGuard` drops accessibility events for blocked banking/password/2FA packages, checks `Settings.canDrawOverlays`, tears down overlays when revoked or on protected apps, hides sensitive content on lock screens (`VISIBILITY_PRIVATE`) |
| Engine ↔ PC control | A stolen session, a changed plan, a replayed job, hostile window text | Owner-only permission, a switch on the PC that is off at every start, approval of the exact text before typing, clicking or closing, single-claim jobs bound to one account and PC, a fixed set of actions checked again in Rust, blocked shells, administration tools, password fields and payment buttons, and stop keys that work without the engine |
| Engine ↔ Window layout | A changed window, a second PC, a lost or false reply, a revoked device, a damaged undo file | Approval covers the exact windows and sides, named by one-use tokens, and any correction needs a new approval. The PC checks each window again before moving it. If any window named in that approval has closed, nothing moves. It writes the move record before the window moves, and refuses to repeat one. If the app stops after the window reaches the intended rectangle and before the record says so, a later check marks that move done only when the same window is still at that rectangle. Any other place stays unknown. Checks and Undo go only to the copy of Vayu that holds that record, including after the app opens again. A damaged record is set aside and is not used to move a window. A reply must fit the job it answers. Revoking a device ends work it asked for, approved, changed or undid. The record keeps window handles, process ids and positions, not titles or document text. Window titles never leave the PC |
| Phone ↔ Engine on the local network | Other devices on the same Wi-Fi, impostor engines, guessing | Off unless `--lan` is given, private addresses only, TLS 1.2 or newer, a pinned authority from the pairing link, a separate one-time code, confirmation on the phone before a new engine is saved, a strong pairing key, pairing limits counted separately from the PC's own, and a deadline for unfinished requests |
| Engine ↔ Speech library | Malformed audio, a crash in native code, a planted library | Format and length checks first, a child process without engine secrets, a time limit, pinned pack hashes, and a library folder chosen only by an environment variable. A library in that folder runs with the engine's privileges, so only the owner should be able to write there |

## Hard-Blocked Categories (Cannot Be Overridden by User Approval)
1. Financial, banking, payment, wallet, and cryptocurrency apps/domains/actions (`HARD_BLOCK_FINANCIAL`)
2. Password managers and credential vaults (`HARD_BLOCK_PASSWORD_MANAGER`)
3. Authenticator and 2FA/TOTP apps (`HARD_BLOCK_AUTHENTICATOR`)
4. System security tampering without extraordinary out-of-band verification (`HARD_BLOCK_SYSTEM_SECURITY`)
5. Unapproved software/package installations (`HARD_BLOCK_UNAPPROVED_INSTALL`)

## Multi-Account & Device Isolation
- Sessions bind to `(account_id, device_id)`.
- Every read/write/search on tasks, reminders, memory, routines, and device lists is filtered by `account_id`. Listing or changing a permission requires the owner. A mixed numeric spreadsheet column is rejected before a file is written.
- Revoking a device via `DELETE /devices/{device_id}` immediately invalidates all session tokens for that device.

## Residual Risks & Open Gates
- Single-process deployment uses process memory for active rate-limit buckets, WebSocket replay buffer, and reversal closures (closures expire across restart).
- A paired client that holds a valid owner session could copy another PC's run ID and answer for its moves. The ID separates honest PCs. It is not a secret or a sign-in.
- The PC's record of moves is a local file. Anyone who can edit that file can change what Undo restores. A damaged file is rejected, and Undo then moves nothing.
- After Vayu opens again, the saved run name lets the engine ask that PC about earlier moves. The name is not a sign-in.
- A single complete window command runs without a review. Layouts, typing, clicking and closing always ask.
- Routine suggestions count repeats across accounts, and `/audit` lists action types and times for all accounts.
- If the computer running a Linux engine sleeps, an approval can look newer than it is.
- Regex credential detection is defense-in-depth, not a complete DLP solution.
- Android runtime overlay behavior, accessibility filtering, and Windows native Tauri builds require physical hardware / target OS verification before public release.
- No public deployment, paid provider calls, or SRIT resource interaction is authorized.
