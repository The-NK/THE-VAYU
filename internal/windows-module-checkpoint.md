# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `96935c53b78ef74c109ba0f08666436acff491aa`
- Package: W12
- Local commit: `92cdc0071b9a3d2daa1b844eed6466ed84f9ddf8`
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was reset to `cursor/windows-native-recovery-be14` at `96935c53b78ef74c109ba0f08666436acff491aa` and was clean before this inspection. The W11 failed show or hide rollback is already on this head.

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
- Failed show or hide that keeps the previous saved visibility and `lock_hidden` flag

## Inspection finding

A genuine hardware-independent defect was found and fixed in the lock hide and reveal path.

Inspected `hide_for_lock` and `reveal_after_lock` in `desktop/src-tauri/src/host.rs`, including the ignored `orb.hide()` and `orb.show()` results and the `lock_hidden` flag.

- **Defect.** Source ignored a failed `orb.hide()` and still set `lock_hidden` true. `reveal_after_lock` cleared `lock_hidden` before `orb.show()` and ignored a failed show, so a failed reveal could not be retried by a later reveal.
- **Fix.** If hide for lock fails, the orb is not marked lock-hidden. If show after lock fails, `lock_hidden` stays set so a later reveal can try again. A real lock screen was not triggered. The native orb window was not observed.
- **Unit coverage.** A failed lock hide without a live window leaves `lock_hidden` as it was. A failed reveal show without a live window keeps `lock_hidden` set. Window hide and show themselves need a live orb window and were not observed.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` | **55 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |
| Native window | Not observed. |
| Real lock screen | Not triggered. |
| Local commit | `92cdc0071b9a3d2daa1b844eed6466ed84f9ddf8` |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. Do not re-probe. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| Blocked | Installed observation of lock hide and reveal after a failed hide or show | Only when an install is authorized. Native orb window was not observed. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume continuation on the coordinator branch

W13 `993215dbc745b5e2612bf7febe6a3b06b324ef91`: a failed restore show or hide puts the window back and keeps the saved visibility. Cargo 56 passed, 38 ignored.
W14 `7bfa123739db4e9ad27243056c1f702142b68e67`: a failed settle or restore move does not save the place the window did not take. Cargo 57 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
W15 `e566dc823bc2f648a99d701b1283d70a18440a93`: a failed hidden place restore no longer shows the orb. Cargo 58 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
W16 `ac288a5dc3ff03ad4975e92a7c7880c53085d758`: a failed always-on-top restore is treated as an overlay restore failure. Cargo 59 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed. After the later environment reset, Cargo and the MSVC linker were not present, so that count was not rerun.
W17 `375fd4e4a3bb1e15f9f843106c0503bb23882402`: a failed drag cancel keeps the start place so a later cancel can try again. Cargo GNU: 61 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed. Tray labels now follow the display locale in source; the native tray was not observed.
W18 `4b7f010bd3fe763723f4bf5cf4026dae99dc08fe`: a failed startup size does not show the orb. Cargo GNU: 62 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
