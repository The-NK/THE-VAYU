# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Base commit: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
- Product commit: `dcec1e63f43e56c2b02d7d1fc8c22b29f329c26e`
- Checkpoint commit: recorded after this product commit on the same branch
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Environment blockers recorded, not re-probed

- One display only. Multi-monitor unplug was not run on hardware.
- No microphone.
- Firmware virtualization false. No Android emulator, Docker, NVDA, or second user session.
- Real workstation lock was not used. Desktop-switch remains the lock stand-in.
- Did not install over an unknown existing app, enable wake, merge, deploy, or force-push.

## Completed repairs left alone

- Engine origin allowlist
- Undo away-and-back (`live_15`, `live_20`)
- Watch re-arm after restart
- DPAPI session resume after restart (`449f267`)

## Defects fixed in this worktree

1. **Lock-state Undo and look.** `look` and `unplace` now refuse when the input desktop is not the user desktop, matching `place`. `open_app` rechecks the same condition. `live_36` switches to another desktop, confirms look and Undo refuse, then puts the window back after return.
2. **Overlay on lock or a secure prompt (R09.09, R138.09).** The host hides the floating orb while the user desktop is unavailable, keeps the saved visibility preference, refuses reopen and expand, and restores the orb after return without treating the hide as a user setting.
3. **Installed-session crash recovery.** A corrupt DPAPI file is cleared and treated as no session. A leftover first-save temp file is finished when the committed file is missing. A later save still replaces the previous token.
4. **Orb clamp, snap, reopen, display identity (R09.03, R09.04, R138.01, R138.02).** Restore keeps a slipped orb on a surviving monitor, recovers to primary when the saved display is gone, snaps on reopen, and persists display identity. Older settings files without identity still load. Unreadable `native.json` is set aside.
5. **Native position commands.** `set_orb_position` clamps and snaps onto a current work area. `clamp_orb_position` uses the native 72 px orb and 8 px margin.

## Tests

| Check | Result |
| --- | --- |
| Baseline `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` on `15545af` | 20 passed, 0 failed, 37 ignored |
| Same unit command after these fixes | **30 passed, 0 failed, 38 ignored** |
| `desktop/src-tauri/live/live.ps1` first full run | 37 passed, 1 failed. `live_9` p95 116 ms. Gate stays 100 ms. |
| Isolated `live_9` quiet rerun | passed. last letter n=100 p50=16 p95=83 max=160 ms |
| Second full `live.ps1` | 37 passed, 1 failed. `live_9` p95 123 ms. Gate stays 100 ms. |
| Isolated `live_9` second quiet rerun | passed. last letter n=100 p50=8 p95=88 max=121 ms |
| Final full `live.ps1` | **38 passed, 0 failed**. `live_9` last letter n=100 p50=20 p95=90 max=182 ms. Gate stays 100 ms. `live_36` passed. |

Notepad and Calculator were closed before every live run. The workstation was not locked.

## Coordinator reruns on the integrated recovery branch

These are separate from the worker table above.

| Check | Result |
| --- | --- |
| `cargo test --bin vayu-desktop` | 30 passed, 0 failed, 38 ignored |
| Full `live.ps1` | 37 passed, 1 failed. `live_9` p95 106 ms. Gate stays 100 ms. |
| Isolated command with an incomplete test name | 0 tests ran. Not a pass. |
| Quiet isolated `live_9` | Passed. p50=9 p95=86 max=163 ms |
| Second full `live.ps1` | 37 passed, 1 failed. `live_9` p95 101 ms. |
| Third full `live.ps1` | 38 passed, 0 failed. `live_9` p50=13 p95=63 max=173 ms. `live_36` passed. |

The installed app was not rebuilt. Real lock screen was not used.

## Remaining defects and blockers

- AT-155 multi-monitor hardware drag, dock, and unplug: one display only.
- Microphone Stop from the orb (`AT-306`): no microphone.
- Real lock-screen observation: desktop-switch stand-in only.
- Installed Stop latency, publisher signing, and physical DPI matrix remain open.
- Android runtime remains blocked by firmware virtualization false.
- `OrbState` is still unused. That warning existed before this work.
- Presentation-mode private preview hiding is not separately detected beyond the lock/secure-desktop check.

## Unfinished backlog

| Priority | Requirement | Next action |
| --- | --- | --- |
| Blocked | AT-155 / R138.07 hardware multi-monitor | Run on a machine with a second display. Do not re-probe this VM. |
| Blocked | AT-306 microphone Stop from orb | Needs a microphone. |
| Blocked | Real lock screen | Needs a physical lock, which this run must not trigger. |
| P2 | Installed-session observation of the new corrupt-file recovery | Install a signed or known candidate only when that install is authorized. |
| P2 | Presentation mode | Detect Windows presentation mode and hide private orb content. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: inspect product commit `dcec1e63f43e56c2b02d7d1fc8c22b29f329c26e` and the following checkpoint commit on this branch, then a hardware run can cover second display, microphone, and a real lock screen. Release stays **NOT READY**.
