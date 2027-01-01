# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `ef347ad1dc82a3535f8d880bc0db718e24c7ceae`
- Package: W11
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was reset to `cursor/windows-native-recovery-be14` at `ef347ad1dc82a3535f8d880bc0db718e24c7ceae` and was clean before this inspection. The W10 failed expand rollback is already on this head.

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
- Failed expand resize or move that restores the previous expanded flag, saved anchor, and window size and place

## Inspection finding

A genuine hardware-independent defect was found and fixed in the orb visibility path.

Inspected `set_orb_visible` in `desktop/src-tauri/src/host.rs`, including the ignored `orb.show()` and `orb.hide()` results, the later `orb_visible` save, and the lock-screen path.

- **Defect.** Source ignored a failed `orb.show()` or `orb.hide()` with `let _`, then still saved the new `orb_visible` flag. If show or hide failed, the saved visibility could disagree with the window. The lock-screen path that stores `lock_hidden` without showing the window stayed in place.
- **Fix.** If show or hide fails, that error is returned, the previous saved visibility is kept, the previous `lock_hidden` flag is restored, and the window is put back to the previous visibility. The native orb window was not observed.
- **Unit coverage.** A failed show or hide without a live window keeps the previous saved visibility and restores `lock_hidden`. The helper that keeps the previous window visibility is covered without a live window. Window restore itself needs a live orb window and was not observed.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` | **54 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |
| Native window | Not observed. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. Do not re-probe. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| Blocked | Installed observation of orb visibility after a failed show or hide | Only when an install is authorized. Native orb window was not observed. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
