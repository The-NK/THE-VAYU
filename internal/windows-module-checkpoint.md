# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Recovery head inspected: `9dffc11a631fd7efd2fec3cf5999cda58e4c99ea`
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**` plus this checkpoint
- Push: not requested and not done

## Worktree reset

The worktree was clean on `cursor/windows-native-recovery-be14` at `4ff277c`. It was reset to `9dffc11a631fd7efd2fec3cf5999cda58e4c99ea` before inspection. No dirty files were present.

## Environment blockers recorded, not re-probed

- One display only. No second monitor.
- No microphone. No real lock screen. No real presentation mode.
- Firmware virtualization false. No nested virtualization.
- Did not install over the existing Vayu install, enable wake, merge, deploy, force-push, or trigger a real lock screen.

## Already integrated, left alone

- Settings crash recovery that finishes a leftover `native.tmp` when `native.json` is missing
- Successful settings load that drops a leftover `native.tmp`
- Session DPAPI leftover-temp recovery, including dropping a leftover `session.dpapi.tmp` after a successful committed load
- Orb keyboard placement, drag cancel, passive expand, and `orb_free` keyboard restore
- Presentation-mode private-preview hiding

## Inspection of lock hide, expand, and restore

Inspected `hide_for_lock`, `reveal_after_lock`, `restore_place`, `set_orb_visible`, `orb_expand`, `build_orb`, and the placement helpers in `desktop/src-tauri/src/host.rs` and `desktop/src-tauri/src/window.rs`.

- `hide_for_lock` hides the overlay and leaves the expanded flag and panel size unchanged.
- `set_orb_visible(true)` skips `restore_place` while the panel is expanded, so a normal hide and show does not move an expanded panel.
- `reveal_after_lock` always called `restore_place`. That path restored the collapsed orb place and wrote it as the window origin, even while the window was still panel-sized.
- `build_orb` starts collapsed, so its restore uses the collapsed size correctly.
- Keyboard `orb_free` restore is still in place. A collapsed restore still snaps a docked place and keeps a keyboard place.

This finding is from the source and from unit tests of the placement math. The native orb window was not observed. A real lock screen was not triggered.

## Defect fixed in this turn

**Lock reveal restored an expanded panel with the collapsed orb origin.** After a lock hide, the panel stayed expanded, but `restore_place` set the window to the collapsed saved place. On a right or bottom dock, that origin plus the panel size sits outside the work area. The unit test `expanded_restore_grows_from_the_collapsed_anchor` shows a 1000×800 work area, a collapsed anchor at 920,720, and a 340×372 panel: the collapsed origin puts the panel past the right and bottom edges, while growing from that anchor keeps it on the work area.

`restore_place` now restores the collapsed anchor, including `orb_free`, and if the panel is still expanded it grows the window from that anchor with the same geometry as `orb_expand`. The saved place remains the collapsed anchor.

## Tests

| Check | Result |
| --- | --- |
| `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` after the expanded restore fix | **44 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop behavior were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. Not weakened. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| P2 | Installed observation of settings crash recovery, keyboard restore, and expanded lock restore | Only when an install is authorized. Native orb window was not observed. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: keep this recovery branch, and use a hardware run for a second display, microphone, lock screen, and presentation mode. Release stays **NOT READY**.
