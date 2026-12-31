# Windows native module checkpoint

Release stays **NOT READY**. This file is the Agent A Windows-module checkpoint for the isolated worktree. It does not change historical ledgers.

- Worktree: `C:\agent\worktrees\a-windows-be14`
- Branch: `cursor/windows-native-recovery-be14`
- Base inspected this turn: `8b2b8c9` on top of recovery head `6be924fdbd330987e616842808b9b04af9763725`
- Coordinator checkout left untouched by this worker: `C:\agent\repos\THE-VAYU`
- Ownership: `desktop/src-tauri/**`, orb capability files, plus this checkpoint
- `orb.tsx` was not edited. The UI worker must call the commands below.
- Push: not requested and not done

## Environment blockers recorded, not re-probed

- One display only. No second monitor.
- No microphone. No real lock screen. No real presentation mode.
- Firmware virtualization false. No nested virtualization.
- Did not install over the existing Vayu install, enable wake, merge, deploy, or force-push.

## Defects fixed in this turn

1. **R138.06 keyboard placement.** The orb window can call `orb_nudge`. The command moves the collapsed orb by the given step, clamps it inside a current work area, and remembers the placement and display identity. It does not snap, so an arrow key can leave the docked edge. The next drag clears that free placement and snaps again on drop.
2. **R138.06 drag cancellation.** `orb_drag` records the position at the start of the drag. `orb_drag_cancel` restores that position and does not snap.
3. **AT-306 focus.** `orb_expand` accepts optional `passive`. A passive expand resizes without taking focus, so a listening Stop control can appear without stealing focus from the window in use. `pc_stop` remains granted to the orb. No PC-control commands were added to the orb capability.

The Stop unit test `a_stop_request_ends_the_step` was timing-racy on this VM: a delayed 5 ms sleep could authorise the post-Stop ticket after the Stop line. The test now stamps the delayed approval before Stop and waits for the next clock millisecond before the later approval. Stop behaviour itself was not changed. The 100 ms `live_9` gate was not changed.

## Orb command contract for the UI worker

Grant these only on the orb window. Do not grant `pc_run`, `pc_enable`, `pc_allow`, `set_orb_position`, or other main-window commands to the orb.

| Command | Arguments | Result | When to call |
| --- | --- | --- | --- |
| `orb_nudge` | `{ dx: number, dy: number }` physical pixels | `{ x: number, y: number }` | Arrow keys on the collapsed orb. Suggested step 16, or 32 with Shift. |
| `orb_drag_cancel` | none | `()` | Escape or pointer cancel during a drag. |
| `orb_drag` | `{ x: number, y: number, done: boolean }` | `()` | Unchanged. First move records the origin. `done: true` still snaps. |
| `orb_expand` | `{ expanded: boolean, passive?: boolean }` | `{ left: boolean, up: boolean }` | User open may omit `passive` or pass `false`. A listening Stop chrome change should pass `passive: true` so focus is not stolen. |
| `pc_stop` | none | `()` | Already granted. Visible Stop while listening should call this. |

`orb.tsx` still has no arrow-key handler and no cancel call. The coordinator must wire those calls.

## Tests

| Check | Result |
| --- | --- |
| First `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop` | 37 passed, 1 failed, 38 ignored. `a_stop_request_ends_the_step` failed on the delayed ticket. |
| Isolated command with an incomplete test name | 0 tests ran. Not a pass. |
| Quiet isolated `control::tests::a_stop_request_ends_the_step` | Flaky: 3 passes and 2 failures in five runs. |
| Full suite after the deterministic Stop unit test | **38 passed, 0 failed, 38 ignored** |
| Live suite | Not run. Typing, click, Undo, and Stop paths were not changed. |
| `live_9` gate | Still `assert!(fence[94] <= 100)`. |

## Prioritized backlog

| Priority | Item | Next action |
| --- | --- | --- |
| P0 | Wire `orb.tsx` to `orb_nudge` and `orb_drag_cancel` | UI worker / coordinator. Use the contract above. |
| P0 | Visible Stop on the native orb while listening (AT-306) | UI worker. Call `pc_stop`. If the orb resizes, call `orb_expand` with `passive: true`. |
| Blocked | AT-155 hardware multi-monitor | Second display required. Do not re-probe this VM. |
| Blocked | AT-306 physical microphone | Needs a microphone. |
| Blocked | Real lock screen and real presentation mode | Do not trigger on this VM. |
| P2 | Installed observation of orb keyboard placement | Only when an install is authorized. |
| Note | `OrbState` is unused | Warning existed before this work. |

## Resume

Stay on `cursor/windows-native-recovery-be14` in `C:\agent\worktrees\a-windows-be14`. Do not push unless asked. Next independent action: integrate the orb command contract into `orb.tsx`, then a hardware run can cover second display, microphone, lock screen, and presentation mode. Release stays **NOT READY**.
