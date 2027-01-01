# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `7a679434b4cb24ef3bbb0f069ca65c0641757ad5`
- Package: W1
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was already clean on `cursor/windows-native-recovery-be14` at `7a679434b4cb24ef3bbb0f069ca65c0641757ad5`. No reset was required. Native sources under `desktop/src-tauri/**` have not changed since `6e973c8`.

## Environment blockers recorded, not re-probed

- One display only. No second monitor.
- No microphone. No real lock screen. No real presentation mode.
- Firmware virtualization false. No nested virtualization.
- Did not install over the existing Vayu install, enable wake, merge, deploy, force-push, or trigger a real lock screen.
- Permission policy was not changed. Routine positioning may proceed. Typing, clicking, and closing still ask first.

## Already integrated, left alone

- Settings crash recovery that finishes a leftover `native.tmp` when `native.json` is missing
- Successful settings load that drops a leftover `native.tmp`
- Session DPAPI leftover-temp recovery, including dropping a leftover `session.dpapi.tmp` after a successful committed load
- Orb keyboard placement, drag cancel, passive expand, `orb_free` keyboard restore, and expanded lock restore
- Presentation-mode private-preview hiding

## Inspection finding

No genuine hardware-independent defect was found. No native source change was made.

Inspected `desktop/src-tauri/src/{main.rs,host.rs,session_store.rs,window.rs,control/layout.rs}` and the client resume and shortcut-error surfaces for session resume, leftover native and session writes, shortcut registration failure, tray recovery, crash recovery, and saved overlay visibility.

- **Session resume.** `session_load` reads the DPAPI token from `app_data_dir`. A successful committed load drops a leftover `session.dpapi.tmp`. A missing committed file finishes a complete temp write. An unreadable committed file is removed so restart does not keep failing. A later save replaces the previous token. Disconnect clears both files. The desktop client calls `sessionLoad` on native start and clears the store if resume fails. The pairing key is not saved.
- **Leftover native and session writes.** Settings leftover `native.tmp` recovery and stale-temp drop are already integrated. Session leftover-temp recovery is already integrated. Undo still treats a leftover `moves.tmp` as an incomplete save: a missing move stays unknown.
- **Shortcut registration failure.** `register_keys` unregisters the current shortcuts, registers the saved open and stop keys, and records `"<key> is used by another app. Choose a different shortcut."` in `key_errors`. `pc_status` returns those errors, and the PC control card shows them. Invalid saved keys are replaced with the defaults before registration.
- **Tray recovery.** `setup` builds the tray on every process start. The menu can open the main window, toggle the overlay, stop PC control, or quit. A second launch uses the single-instance plugin to show the main window. Tray rebuild after Explorer restarts the notification area was not observed, and that observation needs a running native window.
- **Crash recovery.** After `keep_in` writes `moves.json`, a later save crash leaves that committed file in place. A missing `moves.json` beside a leftover temp write is not that committed-save crash path. Settings and session crash paths recover a complete leftover temp write when the committed file is missing.
- **Saved overlay visibility.** `native.json` stores `orb_visible`. `read_saved_file` loads a saved hidden overlay, including older files without a display identity. `build_orb` shows the overlay only when the saved value is visible. Native-window confirmation of that restart path needs an authorized install. The native orb window was not observed.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` | **44 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| Blocked | Installed observation of session resume, tray, shortcut registration, and overlay visibility after restart | Only when an install is authorized. Native orb window was not observed. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
