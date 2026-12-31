# Vayu Architecture Decision Records (ADRs)

## ADR-001: Server-Enforced Ask / Plan / Agent Modes
- **Context**: Users need Cursor-style operational clarity between asking questions safely, previewing multi-step plans without mutation, and executing authorized actions.
- **Decision**: Introduce `AgentMode` (`ask`, `plan`, `agent`) carried on `CommandRequest` and `TaskSession`, enforced deterministically inside `AgentOrchestrator.submit_command`.
  - `ask`: strictly read-only; mutating actions are never invoked.
  - `plan`: runs `PolicyEngine` (hard-blocks still stop immediately), returns `status="planned"` with editable steps and zero side effects. Execution requires explicit `POST /tasks/{task_id}/execute`.
  - `agent`: evaluates policy, gates consequential steps behind bound approvals, and executes permitted tools.
- **Consequences**: Identical prompts produce safe, predictable side-effect profiles. Indirect prompt injection cannot upgrade `mode` or tool authority.
- **Reversibility**: Clients omitting `mode` default to `agent`, preserving full backward compatibility with existing endpoints and tests.

## ADR-002: Bound Approval Digests, Expiry, and Single-Use Replay Protection
- **Context**: Confirmations must bind unambiguously to the exact action, target, recipient, and parameters shown to the user, and expire or invalidate when edited.
- **Decision**: Issue `approval_id`, `plan_version`, `approval_digest` (SHA-256 over canonical action tuples), and `approval_expires_at` (default +300s) when entering `awaiting_confirmation`. `PATCH /tasks/{task_id}/plan` bumps `plan_version` and issues a fresh approval token. `POST /tasks/{task_id}/confirm` rejects mismatches or expired tokens with HTTP 409 and rejects replays after consumption.
- **Consequences**: Modifying a recipient or payload after approval forces renewed explicit consent (AT-035, AT-076, AT-081).
- **Reversibility**: Optional request fields maintain compatibility with legacy callers sending only `{approved, device}`.

## ADR-003: Encrypted Atomic State Checkpoints & Versioned WebSocket Replay
- **Context**: Tasks, reminders, and calendar entries should survive backend restarts without risking corruption or overwriting valid checkpoints with malformed data.
- **Decision**: Persist state in `data_dir/state_checkpoint.enc` using Fernet encryption, schema versioning (`version: 1`), and atomic `.tmp` + `replace`. Validate checksum/schema on load before accepting; never overwrite valid checkpoints with invalid data. Expose `/ws/tasks` with origin & bearer validation, sequential event IDs, and bounded replay buffer for cursor resume (`last_seq`).
- **Consequences**: Process restarts preserve task history, reminders (with UTC instant + IANA timezone), and durable calendar entries; flaky connections recover missed events cleanly.
- **Reversibility**: Deleting `state_checkpoint.enc` resets session state without affecting memory store or audit log.

## ADR-004: Unified Floating Orb Across Browser, Tauri, and Android
- **Context**: The user prioritized a premium floating voice orb without impersonating OS dialogs or bypassing platform permission boundaries.
- **Decision**: Implement a shared authoritative state machine (`idle`, `listening`, `transcribing`, `thinking`, `planning`, `awaiting_approval`, `executing`, `speaking`, `paused`, `completed`, `offline`, `error`) rendered with icon + text labels (never color alone) and reduced-motion support:
  - **Browser**: in-page draggable, edge-snapping, viewport-clamped floating orb sharing the main composer draft; honestly labels system-wide always-on-top as requiring Tauri desktop.
  - **Tauri/Rust**: constrained `window.rs` work-area clamping, edge snapping, and optional `always_on_top` toggle (`withGlobalTauri: false`, zero arbitrary shell/FS).
  - **Android**: optional `VayuFloatingOrbService` gated by `Settings.canDrawOverlays`, tearing down on permission revocation or protected foreground apps, with `VISIBILITY_PRIVATE` persistent notification.
- **Consequences**: Zero deceptive capabilities, consistent state representation, full keyboard and screen-reader access.

## ADR-005: Deterministic Local Default & Capability-Aware Provider Router
- **Context**: Vayu must work reliably offline without paid credentials while cleanly supporting optional configured providers, classifying errors, and avoiding quota retry storms.
- **Decision**: Introduce `ProviderRouter` defaulting to `deterministic_local` (zero external egress). Optional providers (`openai_compatible`, `gemini`) stay `not_configured` unless env credentials are present. Classify 401/403 (`invalid_credentials`), 429 (`rate_limited` with `Retry-After`), shared `project/model` quota exhaustion (`quota_exhausted` cooldown), 503 (`service_unavailable` bounded backoff), timeout, and `malformed_response`.
- **Consequences**: No hidden API calls, no credential exposure in client bundles or logs, honest retryable errors, and measured p50/p95 latency tracking.

## ADR-006: SQLite schema 2 upgrade and disposable rollback
- **Context**: Durable schedules need additive columns without rewriting a schema 1 database in place as the only copy.
- **Decision**: Open a schema 1 database, add the missing schedule columns, and record schema version 2. Backup restore accepts schema 1 or 2. A pre-upgrade copy can be restored on a disposable path and then upgraded again.
- **Consequences**: A legacy schedule survives the upgrade. An unsupported backup schema is refused and the live database stays unchanged.
- **Reversibility**: Restore the pre-upgrade copy onto a separate file. Do not overwrite an open database file on Windows.

## ADR-007: Explicit cross-device plan handoff
- **Context**: A second paired device could start a plan created on another device without a handoff.
- **Decision**: `POST /tasks/{task_id}/execute` from a different device returns 409 `handoff_required` unless the request sets `handoff` true. The originating device can still execute its own plan.
- **Consequences**: A silent cross-device execute writes nothing. An explicit handoff can continue the same task id.
- **Reversibility**: Clients that omit `handoff` keep the stricter refusal. The originating device path stays unchanged.

## ADR-008: Encrypted composer drafts and telemetry opt-out
- **Context**: A failed or disconnected command must not discard the user's unsent text, and optional telemetry must stay off unless a real pathway exists.
- **Decision**: Store drafts in `drafts.enc` per account and session. `GET /telemetry` reports disabled and unsent. Enabling telemetry returns 409 `telemetry_not_implemented`.
- **Consequences**: Another account cannot read the draft. Restart returns the saved draft. No optional telemetry is retained.
- **Reversibility**: Delete `drafts.enc` to clear drafts and the opt-out record. Notes, memory, and the task checkpoint stay separate.

## ADR-009: Read-only storage refusal and held backup
- **Context**: Marking only the main SQLite file read-only could still allow a schedule write through WAL sidecar files. A backup taken during review could replace the artifact under inspection.
- **Decision**: Schedule creation refuses the write when the database, WAL, shared-memory file, or data directory is not writable, and returns 503 `storage_unavailable`. `POST /state/backup` returns 409 `backup_held_for_review` when checkpoint recovery is required, integrity fails, or `backup_hold` is set.
- **Consequences**: A read-only store does not accept a new schedule. A held backup does not export a new blob.
- **Reversibility**: Restore write permission on the database files, or clear `backup_hold`, and backup export works again.
