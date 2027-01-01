# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `7f9e2caf21647c924b1e946066fb3740597125ec`
- Package: W5
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was reset to `cursor/windows-native-recovery-be14` at `7f9e2caf21647c924b1e946066fb3740597125ec` and was clean before this inspection. The W4 save rollback and keyboard-place save repair are already on this head.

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

No genuine hardware-independent defect was found. No native source change was made.

Inspected `settle` and `restore_place` in `desktop/src-tauri/src/host.rs`, including the ignored `Host::update` results, `free_place`, and `pc_status`.

- **Failed save and memory.** `Host::update` already restores the previous in-memory settings when the `native.json` write fails. A failed save from `settle` or `restore_place` therefore leaves `saved.orb`, `saved.orb_display`, and `saved.orb_free` at the last successful values.
- **Later status.** `pc_status` returns visibility, always-on-top, shortcuts, and enable state. It does not return the orb place. A later status read cannot show an unsaved place as current.
- **`free_place`.** `settle` reads `free_place` and does not change it. `restore_place` sets `free_place` from the saved `orb_free` before it tries to save a recovered place. A failed save does not leave that flag ahead of the saved value.
- **Window.** Source shows both functions move the orb and then ignore a failed save. The live window place can differ from the last saved place until a later successful save, restore, or restart. That live move is the current window position. It is not written into memory as a saved place. The native orb window was not observed.
- **Retry.** A later `settle` reads the live window place and tries the save again. A later `restore_place` or restart reads the last successful saved place. Neither path treats the failed save as committed.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` | **48 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. Do not re-probe. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| Blocked | Installed observation of settle, restore, and overlay placement | Only when an install is authorized. Native orb window was not observed. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
