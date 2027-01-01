# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `1ccbe2dbd6cbdf7215c13d19cb7d310327a384b3`
- Package: W6
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was reset to `cursor/windows-native-recovery-be14` at `1ccbe2dbd6cbdf7215c13d19cb7d310327a384b3` and was clean before this inspection.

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

## Inspection finding

A genuine hardware-independent defect was found and fixed in the overlay visibility and always-on-top save path.

Inspected `set_orb_visible` and `orb_on_top` in `desktop/src-tauri/src/host.rs`, including `Host::update`, `pc_status`, the tray overlay toggle, and the orb close handler.

- **Defect.** Source showed the orb window, hid it, or set always-on-top before `Host::update` saved the new flag. A failed save already restored the previous in-memory flag and returned `"This PC couldn’t save the setting."`, and it did not announce a new status. The window had already changed. A later `pc_status` read then reported the previous saved `orb_visible` or `orb_on_top` while the window still had the unsaved value.
- **Fix.** A failed visibility or always-on-top save still returns that error. After the in-memory rollback, the orb window is put back to the last saved visibility and always-on-top values. A failed save on the locked-desktop visibility path restores the previous `lock_hidden` flag and does not change the window. The native orb window was not observed.
- **Unit coverage.** A failed save without a live window keeps the previous `orb_visible` and `orb_on_top` values, and `pc_status` reports those saved flags. Window restore itself needs a live orb window and was not observed.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` | **49 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. Do not re-probe. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| Blocked | Installed observation of overlay visibility and always-on-top after a failed save | Only when an install is authorized. Native orb window was not observed. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
