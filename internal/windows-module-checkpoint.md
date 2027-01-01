# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Inspected head: `f528890f9aa6300d76b549207272767ee9751e77`
- Package: W2
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree

The worktree was reset to `cursor/windows-native-recovery-be14` at `f528890f9aa6300d76b549207272767ee9751e77` and was clean before this inspection. Native sources under `desktop/src-tauri/**` have not changed since `6e973c8`.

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

Inspected `desktop/src-tauri/src/{main.rs,host.rs,window.rs,control/{mod.rs,win.rs}}`, `desktop/src-tauri/capabilities/orb.json`, and the read-only client command surfaces in `desktop/src/orb.tsx` and `desktop/src/App.tsx` for the native orb Stop, keyboard placement, drag cancel, and saved overlay visibility path.

- **Native orb Stop.** `orb.json` grants the orb window `allow-pc-stop`. `pc_stop` calls `STOP.stop()`. `control::run` checks that stop line before acting, and typing, clicking, and scrolling check it again while they run. The expanded executing Stop invokes `pc_stop`. The collapsed listening Stop sends an orb `stop` action; that client path is not a native command. Stop-line coverage is `a_stop_request_ends_the_step`. The native orb window was not observed.
- **Keyboard placement.** `orb_nudge` refuses an expanded panel and a locked desktop, moves by the requested step, clamps without snapping, and stores `orb_free`. Restore and settle keep a saved keyboard place off the docked edge. Unit tests cover clamp, restore, and a saved free placement. The native orb window was not observed.
- **Drag cancel.** `orb_drag` records the start place and keeps a saved keyboard place until a finished drag snaps. `orb_drag_cancel` restores that start place and restores `free_place` from saved `orb_free`. A missing origin keeps the current place. The unit test `cancelled_drag_restores_the_position_from_the_start` covers the geometry helper. The native orb window was not observed.
- **Saved overlay visibility.** `native.json` stores `orb_visible`. `read_saved_file` loads a saved hidden overlay, including older files and a recovered leftover temp write. `build_orb` shows the overlay only when the saved value is visible and the user desktop is available. Hide and show persist through `set_orb_visible`. Native-window confirmation of the restart path needs an authorized install. The native orb window was not observed.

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
| Blocked | Installed observation of native orb Stop, keyboard placement, drag cancel, and overlay visibility after restart | Only when an install is authorized. Native orb window was not observed. Do not replace the installed app. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, presentation mode, and installed native observation. No ledger row was marked verified. Release stays **NOT READY**.
