# Agent A · Native product

Private checkpoint on the isolated Agent A branch. The central AX ledger and historical ledgers were not changed. Release stays **NOT READY**.

## Snapshot

- Branch: `cursor/native-a-a11y-3c3f`
- Parent Agent A head: `4b458602cf602110efeb434aeb7ed0cbe46b52da` on `cursor/native-product-agent-a-3c3f`
- Common baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736` on `cursor/native-desktop-control-31a3`, targeting `vayu/private-voice` at `6ca196ed583eddee9a299c8ea0ffe3032bd6d433`
- Previous tested product revision: `96237e214068cb4c6ec0c55a8c4e58e420a79f12`
- Tested product revision for this slice: `5cb3579c9b575bd62ad996657e7f6d3a4c013faa`
- This slice: desktop accessibility and floating-control UI in the browser. Native live window tests were not run.
- Runner: Windows Server 2022 VM, Edge as the Playwright browser, stand-in engine and Tauri bridge. No NVDA, no TalkBack.
- Installed app: not replaced.
- Untouched: Agent B branch, `docs/ax-current.csv`, historical ledgers, installed binary, merge, deploy, publish

## First work · J01 and J04

Baseline reproduction on this candidate, before the repair: `live_15_undo_keeps_a_window_moved_away_and_back` failed because Undo reported `Put Vayu Fixture back where it was.` after the fixture was moved away and exactly back. `live_6_study_layout_keeps_typing_and_undoes_only_its_own_moves` failed at the same ownership check. Geometry alone could not see that later revision.

Repair in `desktop/src-tauri/src/control/layout.rs`:

- A dedicated WinEvent thread pumps messages so out-of-context move events are delivered without a host `watch()` call.
- Only windows Vayu has placed are watched.
- Undo waits briefly for late move events, then keeps a window whose later revision is recorded even if the visible rectangle matches the earlier receipt.
- Own `SetWindowPos` events are ignored by generation time.

Regression: `live_15` moves the fixture away and back without a manual `watch()` call. `live_14` covers a closed target and a same-title replacement.

## Observed this run

Product repair `5cb3579c9b575bd62ad996657e7f6d3a4c013faa` was tested from this branch. These are browser and harness observations. They do not close installed AX-10 or AX-11 rows.

| Check | Result |
| --- | --- |
| `npm run build` | typecheck and Vite build passed |
| `desktop/session_state.mjs` with Edge | 17 cases passed |
| Idle dashboard 390×844 after stand-in pairing | Send fully in view at 44×44. No horizontal overflow. Approve, Cancel, Stop and Undo absent because no review was active. |
| Review dashboard 390×844, long Telugu and Hindi summary, 100% text | Approve plan and Cancel started below the viewport at y 1238. After scroll both were fully in view at 44 px height. No horizontal overflow. |
| Review dashboard 390×844, 130% text, en-XA, before repair | `data-text-scale` was 130, but body stayed 16 px and Approve plan stayed 14 px. |
| Review dashboard 390×844, 130% text, after repair | Body 20.8 px. Approve plan and Cancel 18.2 px and 46 px high. Both started below the viewport and were fully in view after scroll. No horizontal overflow. Keyboard focus on Approve plan showed a 3 px solid outline. |
| Stop and Undo at 390×844 and 130% after repair | Both started below the viewport and were fully in view after scroll. Font 18.2 px. |
| Browser floating orb, before repair | Enter did not expand the orb. Click did. Escape after click restored focus to the orb. |
| Browser floating orb, after repair | Enter expanded the panel and moved focus to the command draft. Escape collapsed it and restored focus to the orb. Status text was Idle. |
| Native `orb.html` at 340×372, stand-in bridge | Compact labels Idle, Listening, Thinking, Waiting for approval, Applying, Interrupted, Stopped, Offline and Failed were present after waiting for the view update. |
| Native orb review at 340×372 and 130%, long labels | Waiting for approval was visible. Approve, Cancel, Speak and Swap sides were 44 px high and fully in view. Approve wrapped onto a second footer row. |
| Native orb choice, long Telugu and Hindi labels, 130% | Labels were not clipped. The Hindi choice started below the visible ask area and was fully in view after scroll. Cancel stayed in view. |
| Native orb Stop and Undo at 130% | Both 44 px high and fully in view. |
| Native orb non-editable review, after repair | Focus moved to Approve. Escape from an editable review restored focus to the orb button. |
| NVDA / TalkBack | Not run. |

## Defects reproduced and repaired

1. Text scale 130% did not change body or button type size, because `--text-scale` was set on a descendant of `body` and buttons used a fixed 14 px size.
2. The in-page floating orb ignored keyboard Enter and Space, because expand ran only on pointer-up.
3. A non-editable floating review opened without moving focus into the dialog.
4. Floating-control buttons were 32 px high, header icon buttons were 30 px wide, and long choice labels were clipped when the ask list shrank them.

The dashboard review, Stop and Undo controls still start below a 390×844 fold when the task card is long. Scrolling brought each measured control fully into view. That is a browser layout observation, not an installed AX-11.3 pass.

## Checkpoint · AX-08.3 / J04

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-08.3 lead A; J04 |
| Initial symptom and working control | After away-and-back, Undo restored the fixture. Untouched Undo still put a window back in `live_6` and `live_10`. |
| Source and test locations | `desktop/src-tauri/src/control/layout.rs`, `live_15`, `live_6` |
| Affected interfaces and counterpart owner | Native receipt ownership. Agent B service policy unchanged. |
| Steps and independent expected outcome | Place a disposable window, move it away and exactly back, request Undo. The later revision stays. |
| Actual observation and effect counts | `live_15` kept the placed rectangle. `live_6` kept Notepad and restored only the untouched fixture. |
| Evidence class and redacted artifact reference | LIVE harness on disposable windows. Not an installed-app observation. |
| Candidate revision and configuration | `96237e214068cb4c6ec0c55a8c4e58e420a79f12`, interactive desktop, fixture `Vayu Fixture` |
| Finding, severity and affected scope | Ownership miss on this candidate before repair. Installed binary was not retested. |
| Repair revision and independent retest | Repaired in `96237e2`. Agent C has not independently observed this checkpoint. |
| Unresolved dependency and next executable action | Repeat J04 on the installed candidate only after an authorized install. Do not replace the installed app from this branch. |
| Safe pause and rollback boundary | Revert `96237e2` on this branch. Installed app unchanged. |

## Checkpoint · AX-06.2 / J01 / BX-048

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-06.2 lead A; BX-048 lead A; J01 |
| Initial symptom and working control | Historical installed check remains history until shown applicable. |
| Source and test locations | `live_14_a_replaced_window_does_not_take_the_old_layout` |
| Affected interfaces and counterpart owner | Native window identity. B owns planner schema. |
| Steps and independent expected outcome | Close the chosen fixture after review, open a same-title replacement, apply the old token. Neither remaining original nor replacement moves. |
| Actual observation and effect counts | Place failed with `The windows may have changed since you reviewed them. Ask again.` Both remaining rectangles were unchanged. |
| Evidence class and redacted artifact reference | LIVE harness. Installed Telugu Study space case was not rerun. |
| Candidate revision and configuration | `96237e214068cb4c6ec0c55a8c4e58e420a79f12` |
| Finding, severity and affected scope | Harness refusal held. Installed case remains open. |
| Repair revision and independent retest | No new product change was required for this harness case. C has not retested. |
| Unresolved dependency and next executable action | Installed two-Notes Telugu reproduction on a clean profile, after authorization. |
| Safe pause and rollback boundary | Installed app unchanged. |

## Other observed client work

- Desktop orb states now use the text labels Idle, Waiting for approval, Applying, Interrupted, Stopped and Failed. A live uncertain result maps to Interrupted. Browser observation only.
- Android `VoiceCaptureGate` ignores a cancelled capture generation. `CommandScreen` shows Listening, Thinking, Waiting for approval, Applying, Stopped, Failed, Interrupted, Offline and Idle. Unit tests passed. No device UI was observed.
- BX-024 stays PARTIAL. This machine has no microphone. Installed hide, minimize, restore, stop, exit and sign-in were not rerun.

## Reconciliation

Parallel ledger `docs/parallel/native-ledger.csv` still has 2,339 assignment rows. Rows not listed below remain `NOT_RUN`. No parallel row is `VERIFIED`. AX-11.1 through AX-11.4 stay `NOT_RUN` because this slice recorded browser evidence only.

- IMPLEMENTED_NOT_VERIFIED: AX-06.2, AX-08.2, AX-08.3, AX-09.1, BX-047, BX-048, BX-050, BX-066
- BLOCKED: BX-024, AX-27.1
- Central `docs/ax-current.csv` unchanged: VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18
- Installed, physical, second-monitor, NVDA, TalkBack, microphone, emulator and pairing checks remain open
- Joint client/service runs with Agent B were not started
- Release recommendation: **NOT READY**

## Next independent action

Agent C can inspect `5cb3579c9b575bd62ad996657e7f6d3a4c013faa` and the earlier product commit `96237e214068cb4c6ec0c55a8c4e58e420a79f12`. Installed AX-11 still needs a native window, system text size, and NVDA. Do not treat the browser bounds above as installed evidence.

## Interface proposal

No shared service contract change. Native move receipts remain on the Windows client. Agent B keeps common authorization and planner schemas. A stale or replaced window still fails closed and asks for a new review. The floating view gained optional `textScale` and `highContrast` fields for the native orb window only.
