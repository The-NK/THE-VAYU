# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Recovery head inspected: `6be924fdbd330987e616842808b9b04af9763725`
- Product commit: recorded with this checkpoint on the same branch
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree reset

The worktree was clean on `cursor/windows-native-recovery-be14` at `6d26683`. It was reset to `6be924fdbd330987e616842808b9b04af9763725` before inspection. No dirty files were present.

## Environment blockers recorded, not re-probed

- One display only. Multi-monitor unplug was not run on hardware.
- No second monitor.
- No microphone.
- Firmware virtualization false. No Android emulator, Docker, NVDA, or nested virtualization.
- Real workstation lock was not used. Desktop-switch remains the lock stand-in.
- Real presentation mode was not entered. This VM is expected to report presentation mode false.
- Did not install over the existing Vayu install, enable wake, merge, deploy, or force-push.

## Already integrated, left alone

- Engine origin allowlist
- Undo away-and-back (`live_15`, `live_20`)
- Watch re-arm after restart
- DPAPI session resume after restart
- Lock-state Undo, look, and overlay hide
- Orb clamp, snap, reopen, and display identity
- Presentation-mode private-preview hiding (R138.09). Detection uses `SHQueryUserNotificationState` and only `QUNS_PRESENTATION_MODE`. The client fetches `pc_status` on start and listens for `pc-status`. The host announces when the query changes. This worker did not redo that work.

## Defect fixed in this worktree

**Installed settings crash recovery.** `native.json` is written through `native.tmp` and then renamed. Load previously treated a missing or unreadable committed file as defaults and ignored a complete leftover temp write. After a crash before the first rename, allowed apps, orb place, visibility, and shortcuts were lost. Load now finishes a complete leftover `native.tmp` when the committed file is missing, and recovers that temp write after an unreadable `native.json` is set aside. A readable committed file still wins over a leftover temp write.

## Files inspected

- `desktop/src-tauri/src/host.rs` — settings load/save, lock hide, presentation announce, orb restore
- `desktop/src-tauri/src/window.rs` — clamp, snap, restore, overlay and private-preview gates
- `desktop/src-tauri/src/session_store.rs` — DPAPI save, load, clear, leftover temp recovery
- `desktop/src-tauri/src/control/layout.rs` — Undo record open, leftover `moves.tmp`, look/place/Undo lock and Stop rechecks
- `desktop/src-tauri/src/control/win.rs` — presentation query, user-desktop check, execute path
- `desktop/src-tauri/src/control/uia.rs` — click, type, and scroll Stop checks
- `desktop/src-tauri/src/control/mod.rs` — Stop line and presentation query export
- `desktop/src-tauri/src/control/live.rs` — live Undo restart, lock stand-in, 100 ms `live_9` gate
- `desktop/src-tauri/src/main.rs` — session commands and `set_orb_position`
- `desktop/src-tauri/src/safety.rs` — app and path gates
- `desktop/src/App.tsx`, `desktop/src/native.ts`, `desktop/src/orb.tsx` — presentation masking follow-through, inspected only
- `internal/windows-module-checkpoint.md` — this checkpoint

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` after the settings recovery | **35 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |

The workstation was not locked. Real presentation mode was not entered.

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 / R138.07 hardware multi-monitor | Run on a machine with a second display. Do not re-probe this VM. |
| Blocked | AT-306 microphone Stop from orb | Needs a microphone. |
| Blocked | Real lock screen | Needs a physical lock, which this run must not trigger. |
| Blocked | Real presentation mode | Needs Windows presentation mode, which this run must not enter. |
| P2 | Installed observation of settings and session crash recovery | Install a signed or known candidate only when that install is authorized. |
| P2 | Installed Stop latency, publisher signing, physical DPI matrix | Needs an authorized installed build and hardware matrix. |
| P2 | Android runtime | Firmware virtualization is false. |
| Note | `OrbState` is unused | Warning existed before this work. |
| Note | Leftover `moves.tmp` | A missing receipt stays unknown. A later save replaces `moves.json`, so a crash after the committed Undo record exists keeps the previous receipts. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, leave presentation-mode detection as integrated, and use a hardware run for a second display, microphone, a real lock screen, and real presentation mode. Release stays **NOT READY**.
