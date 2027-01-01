# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `b5dbb054722881db5c6ea36ec81102dad7ba301d`
- Package: W9
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was reset to `cursor/windows-native-recovery-be14` at `b5dbb054722881db5c6ea36ec81102dad7ba301d` and was clean before this inspection. The W8 keyboard-nudge window restore is already on this head.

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

## Inspection finding

A genuine hardware-independent defect was found and fixed in the orb reset path.

Inspected `orb_reset` and `restore_place` in `desktop/src-tauri/src/host.rs`, including the first reset save, the later restore save, and the last saved place, display, and free flag.

- **Defect.** Source cleared the saved orb place, then `restore_place` moved the window and tried to save the restored place. If that later save failed, W7 put the window back to the pre-restore position, but the earlier reset save had already cleared the saved place. Memory then said the place was reset while the window was back at the old place. If the first reset save itself failed, W4 already rolled memory back, and that command returned before `restore_place`, so the window was not moved.
- **Fix.** A failed reset restore now puts the previous saved place, display, and free flag back in memory, restores `free_place` from that saved flag, and puts the window at the pre-reset place. The W4, W6, W7, and W8 restores are unchanged. The native orb window was not observed.
- **Unit coverage.** A failed first reset save without a live window keeps the previous saved place, display, and free flag. After a successful clear, a failed restore save without a live window is rolled back to that previous saved place, display, and free flag. The helper that chooses the pre-reset window place is covered without a live window. Window restore itself needs a live orb window and was not observed.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` | **52 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. Do not re-probe. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| Blocked | Installed observation of orb reset after a failed restore save | Only when an install is authorized. Native orb window was not observed. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
