# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Recovery head inspected: `7e5e144b134485d1defdf10fc3a0f05ff929ac46`
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree reset

The worktree was clean on `cursor/windows-native-recovery-be14` at `8b00e1f`. It was reset to `7e5e144b134485d1defdf10fc3a0f05ff929ac46` before inspection. No dirty files were present.

## Environment blockers recorded, not re-probed

- One display only. No second monitor.
- No microphone. No real lock screen. No real presentation mode.
- Firmware virtualization false. No nested virtualization.
- Did not install over the existing Vayu install, enable wake, merge, deploy, or force-push.

## Already integrated, left alone

- Settings crash recovery that finishes a leftover `native.tmp` when `native.json` is missing
- Orb keyboard placement, drag cancel, and passive expand
- Presentation-mode private-preview hiding
- Session DPAPI leftover-temp recovery

## Defect fixed in this turn

**Stale settings temp write.** When `native.json` loaded successfully, `read_saved_file` kept the committed file and left a leftover `native.tmp` on disk. A later unreadable `native.json` could then recover that stale temp write and revive older allowed apps, orb place, and visibility. A successful committed load now deletes the leftover temp write. Recovery from `native.tmp` still happens only when the committed file is missing or unreadable at that same load.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` after the stale-temp drop | **39 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| P2 | Installed observation of settings crash recovery | Only when an install is authorized. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, and presentation mode. Release stays **NOT READY**.
