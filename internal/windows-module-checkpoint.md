# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `cd96abed03911d93b91b2c1cb1fcd06f89fa831e`
- Package: W3
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was reset to `cursor/windows-native-recovery-be14` at `cd96abed03911d93b91b2c1cb1fcd06f89fa831e` and was clean before this inspection. Native sources under `desktop/src-tauri/**` have not changed since `6e973c8`.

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

No genuine hardware-independent defect was found. No native source change was made.

Inspected `desktop/src-tauri/src/{main.rs,host.rs,session_store.rs}`, `desktop/src-tauri/capabilities/default.json`, and the read-only client resume and shortcut surfaces in `desktop/src/{App.tsx,native.ts,api/client.ts,components/PcControlCard.tsx}` for a failed native session load or shortcut registration that would leave the client claiming a live session or a working shortcut.

- **Failed native session load.** `session_load` reads the DPAPI token from `app_data_dir`. A missing store returns `None`. An unreadable committed file is removed, and an unreadable temp write is dropped, so the command returns `None` rather than a token. A failed temp rename returns an error. The desktop client calls `sessionLoad` on native start. A missing or empty token leaves the client unpaired. A thrown load disconnects, ends the session, and asks native to clear the store. A restored token is adopted only after that load, and `getSessionMe` still has to succeed before the client stays connected. The pairing key is not saved. Unit tests cover an unreadable session, a leftover temp write, and a later save replacing the previous token. Installed observation of resume was not made.
- **Failed shortcut registration.** `register_keys` unregisters the current shortcuts, registers the saved open and stop keys, and records `"<key> is used by another app. Choose a different shortcut."` in `key_errors` when `register` fails. `pc_status` and the `pc_keys` reply both return those errors. The PC control card shows each `key_errors` entry. Invalid saved keys are replaced with the defaults before registration. `pc_keys` still returns the status after a registration failure, so the client receives the error list with the selected keys. The native shortcut registration itself was not observed.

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
| Blocked | AT-306 physical microphone | Needs a microphone. Do not re-probe. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| Blocked | Installed observation of session resume and shortcut registration | Only when an install is authorized. Native window and shortcut registration were not observed. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
