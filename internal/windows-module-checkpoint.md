# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `72b8ee6f56f95fcc1e308eef3b8bc832e36b2b11`
- Package: W4
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was reset to `cursor/windows-native-recovery-be14` at `72b8ee6f56f95fcc1e308eef3b8bc832e36b2b11` and was clean before this inspection. Native sources under `desktop/src-tauri/**` had not changed since `6e973c8` until this package.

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

## Inspection finding

A genuine hardware-independent defect was found and fixed in the native settings save path.

Inspected `desktop/src-tauri/src/host.rs` `pc_enable`, `set_enabled`, `Host::update`, and the `native.json` save callers. Read `desktop/src/native.ts` and `desktop/src/components/PcControlCard.tsx` only to see what the client does with the returned status. Also read the settings card save calls in `desktop/src/components/SettingsCenter.tsx`.

- **Failed settings save.** `Host::update` applied the change to the in-memory `Saved` value, then wrote `native.json`. A failed write returned `"This PC couldn’t save the setting."` and left the new value in memory. Callers that return that error (`pc_allow`, `pc_keys`, `orb_visible`, `orb_on_top`, `orb_reset`, expand) therefore still left the unsaved setting in memory. The client treats a thrown save as a refusal and does not take a success status from that reply, but `pc_status`, `pc_apps`, and a later `pc-status` event read the in-memory host. Those reads could then show the unsaved allowed-app, shortcut, or overlay setting as current. `settle`, `restore_place`, and `orb_nudge` ignore the save error, so they had the same in-memory leak.
- **Fix.** A failed `Host::update` now restores the previous in-memory settings and drops a leftover `native.tmp`. `orb_reset` clears the runtime keyboard-place flag only after that save succeeds. Unit tests cover a failed save keeping the previous in-memory allowed-app, shortcut, and overlay values, and a successful save keeping the new value.
- **PC-control enable.** `pc_enable` is not a `native.json` save. PC control starts off and is never stored. `set_enabled` writes the in-memory switch and `pc_enable` returns that status. The command has no error return, so it cannot report `enabled: true` after a failed enable. On this Windows host, `enabled && cfg!(windows)` keeps the requested switch. The client applies the returned status only when `pc_enable` resolves.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` | **46 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. Do not re-probe. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| Blocked | Installed observation of PC-control enable and settings save | Only when an install is authorized. Native window observation was not made. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
