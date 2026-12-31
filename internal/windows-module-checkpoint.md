# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Recovery head inspected: `89428cbb8718e52668eb6cfddc7c8986a79778ab`
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree reset

The worktree was clean on `cursor/windows-native-recovery-be14` at `8f6733d`. It was reset to `89428cbb8718e52668eb6cfddc7c8986a79778ab` before inspection. No dirty files were present.

## Environment blockers recorded, not re-probed

- One display only. No second monitor.
- No microphone. No real lock screen. No real presentation mode.
- Firmware virtualization false. No nested virtualization.
- Did not install over the existing Vayu install, enable wake, merge, deploy, or force-push.

## Already integrated, left alone

- Settings crash recovery that finishes a leftover `native.tmp` when `native.json` is missing
- Successful settings load that drops a leftover `native.tmp`
- Session DPAPI leftover-temp recovery, including dropping a leftover `session.dpapi.tmp` after a successful committed load
- Orb keyboard placement, drag cancel, and passive expand
- Presentation-mode private-preview hiding

## Inspection of remaining recovery and native paths

Files inspected: `desktop/src-tauri/src/{main.rs,host.rs,window.rs,session_store.rs,safety.rs,control/{mod.rs,win.rs,layout.rs,uia.rs,live.rs}}`, `desktop/src-tauri/capabilities/{orb.json,default.json}`, and `desktop/src-tauri/tauri.conf.json`.

- Session load already drops a leftover temp write after a successful committed read. Not redone.
- Settings load already drops a leftover `native.tmp` after a successful committed read. Not redone.
- Undo leftover `moves.tmp` stays conservative: a missing move remains unknown, and a missing `moves.json` with a leftover temp write is not the committed-save crash path after `keep_in` has written the record.
- Installed settings and Undo records are in `%APPDATA%\com.vayu.desktop`. On this Windows host, Tauri `app_config_dir` and `app_data_dir` both resolve there. `%LOCALAPPDATA%\com.vayu.desktop` holds the webview only. No installed-path mismatch was found. `session.dpapi` was not present in that folder at inspection time.
- Rust `fs::rename` on this host replaces an existing destination, so a second unreadable settings or Undo file can still be set aside.

## Defect fixed in this turn

**Keyboard orb place was snapped away on restore.** Arrow-key placement clamps and remembers an off-edge position, and settle keeps that free place only while the process is running. Showing the orb again, recovering after a lock hide, or restarting called `restore_place`, which always snapped to the nearest edge and then saved the docked coordinates. The keyboard place did not survive hide, lock recovery, or restart.

A keyboard place is now stored as `orb_free` in `native.json`. Restore and the next settle clamp that place and do not snap it. A docked place still snaps. Older settings files without `orb_free` keep the previous snap-on-restore behavior. A finished drag docks again. Cancelling a drag keeps the saved keyboard place.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` after the keyboard restore fix | **42 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| P2 | Lock hide while the panel is expanded restores with the collapsed orb size | Inspect on a later hardware-independent pass if a unit-testable geometry helper is warranted. Native orb window was not observed. |
| P2 | Installed observation of settings crash recovery and keyboard restore | Only when an install is authorized. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, and presentation mode. Release stays **NOT READY**.
