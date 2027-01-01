# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `76c5c6e1a34adab1d186e7b162ffe6e0893626d8`
- Package: W10
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was reset to `cursor/windows-native-recovery-be14` at `76c5c6e1a34adab1d186e7b162ffe6e0893626d8` and was clean before this inspection. The W9 failed reset-restore rollback is already on this head.

## Environment blockers recorded, not re-probed

- One display only. No second monitor.
- No microphone. No real lock screen. No real presentation mode.
- Firmware virtualization false. No nested virtualization.
- Did not install over the existing Vayu install, enable wake, merge, deploy, force-push, or trigger a real lock screen or presentation mode.
- Permission policy was not changed. Routine positioning may proceed. Typing, clicking, and closing still ask first.

## Already integrated, left alone

- Settings crash recovery that finishes a leftover `native.tmp` when `native.json` is missing
- Successful settings load that drops a leftover `native.tmp`
- Session DPAPI leftover-temp recovery, including dropping a leftover `session.dpapi.tmp` after a successful committed load
- Orb keyboard placement, drag cancel, passive expand, `orb_free` keyboard restore, and expanded lock restore
- Presentation-mode private-preview hiding
- Failed `native.json` save that restores the previous in-memory setting
- Failed keyboard-place save that restores `free_place` from saved `orb_free` and returns the save error
- Failed overlay visibility or always-on-top save that restores the window to the last saved flags
- Failed settle or restore place save that puts the window back to the position it had before that failed move
- Failed keyboard-nudge save that puts the window back to the position it had before that nudge
- Failed reset restore that restores the previous saved place, display, and free flag

## Inspection finding

A genuine hardware-independent defect was found and fixed in the orb expand path.

Inspected `orb_expand` in `desktop/src-tauri/src/host.rs`, including the saved-anchor write, the expanded flag, the resize, and the move.

- **Defect.** Source saved the expand anchor with `host.update` and stored `host.expanded` before `orb.set_size` and `orb.set_position`. If that resize or move failed, the expanded flag could already be the new value and the saved anchor could already be written, while the window did not finish changing. The lock-screen refusal stayed in place.
- **Fix.** If the resize or move fails, the previous expanded flag is restored, the previous saved anchor is restored when this call wrote a new one, and the window is put back to the size and place it had before that failed expand. The native orb window was not observed.
- **Unit coverage.** A failed expand window change without a live window restores the previous expanded flag and, when this call wrote a new anchor, the previous saved anchor. The helper that keeps the pre-expand size and place is covered without a live window. Window restore itself needs a live orb window and was not observed.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` | **53 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |
| Native window | Not observed. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. Do not re-probe. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| Blocked | Installed observation of orb expand after a failed resize or move | Only when an install is authorized. Native orb window was not observed. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
