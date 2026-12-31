# Agent A · Native product

Private checkpoint on the isolated Agent A Windows worktree branch. The central AX ledger and historical ledgers were not changed. Release stays **NOT READY**.

## Snapshot

- Branch: `cursor/native-a-windows-3c3f`
- Worktree: `C:\agent\worktrees\native-windows`
- Parent Agent A branch: `cursor/native-product-agent-a-3c3f` at `4b458602cf602110efeb434aeb7ed0cbe46b52da`
- Common baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736` on `cursor/native-desktop-control-31a3`, targeting `vayu/private-voice` at `6ca196ed583eddee9a299c8ea0ffe3032bd6d433`
- Tested product revision: `b974b34a1735f17a06aa947786763287978f9d78`
- Documentation revision: this checkpoint commit, recorded after the product commit
- Wave 15 documentation revision: this commit, after development-build orb observations
- Runner: Windows Server 2022 VM, one interactive desktop, one display `DISPLAY2` 1024x768, no microphone, no second monitor, no NVDA, no TalkBack, no Android device or emulator attached. `query user` listed only `docker` on the console.
- Toolchain observed this run: rustc 1.101.0, cargo 1.101.0, node v22.24.0, WebView2 131.0.2903.86
- Machine class: Cloud Hypervisor, model cloud-hypervisor, Windows Server 2022 Datacenter 10.0.20348. These Windows results are VM results.
- Installed app: not replaced. This slice searched for an installed Vayu executable and did not find one. Historical installed exe `BE8ECAE7158FE67D65CF8D7455A702C92DA15FFCCF36D486D6A8C5F268C7C413` was absent. No install, upgrade or uninstall was run.
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking and closing still ask first
- Wake stays off
- Untouched: Agent B branch, `docs/ax-current.csv`, historical ledgers, installed binary, merge, deploy, publish
- Shared checkout `C:\agent\repos\THE-VAYU` stayed at `4b458602cf602110efeb434aeb7ed0cbe46b52da`

## First work · J01 and J04

Earlier Agent A work on `cursor/native-product-agent-a-3c3f` repaired away-and-back Undo ownership in `96237e214068cb4c6ec0c55a8c4e58e420a79f12`. This slice continued from `4b458602cf602110efeb434aeb7ed0cbe46b52da` and kept `live_14` and `live_15` passing.

## Repair this run

`live_20` reproduced a restart ownership miss: after the saved record was reopened, moving a fixture away and exactly back let Undo restore it. `reset_book` had left the in-memory watch list empty, and `keep_in` did not re-arm loaded receipts.

Repair in `desktop/src-tauri/src/control/layout.rs`:

- `keep_in` now calls `watch()` after loading receipts, so a new process arms placed windows before the next user edit.
- Test `reset_book` clears watch state, matching a new process.

`live_7` also failed once in the full suite because the live harness stamped the approval after listing Start-menu apps. `go_as` now stamps the ticket first, so Stop still fences a delayed request.

## Observed this run

These are harness and unit observations on disposable windows. They do not close installed Study space, installed restart, or installed Stop cases.

| Check | Result |
| --- | --- |
| `cargo test` unit | 18 passed, 37 ignored |
| `desktop/src-tauri/live/live.ps1` | 37 passed, 0 failed on the passing rerun. An earlier suite this run failed `live_9` at p95 120 ms. |
| `live_14` replacement | Place failed. Remaining original and replacement stayed where they were. |
| `live_15` away-and-back | Undo kept the fixture: `You moved Vayu Fixture after Vayu did. It stays as it is.` |
| `live_16` two-move restart | After reopening the saved record, Undo put both windows back. A second Undo made no further move. |
| `live_17` acknowledgement loss | Check settled the unfinished receipt without moving the window. Replay of the same step was refused. Undo then restored the fixture. |
| `live_18` restart replacement | Undo reported the original window closed. The replacement stayed where it was. |
| `live_19` acknowledgement loss plus later move | Check stayed unverified. Undo kept the moved window. |
| `live_20` restart away-and-back | After the watch repair, Undo kept the later revision. |
| `live_21` one damaged receipt | Damaged receipt made no write. The other receipt still restored its window. |
| `live_22` same-title choice | Two fixture windows refused an unchosen click. Closing one candidate invalidated the old review. A fresh look then moved exactly one window. |
| `live_23` same-title focus | Focus with two same-title windows was refused. Place moved one reviewed window and left the other. |
| `live_24` blocked apps | Command Prompt, PowerShell, Registry Editor and Task Manager were refused. The ordinary fixture click still ran. |
| `live_6` study layout | Passed in the full `live.ps1` suite. Isolated runs of essay-setup tests failed when this session left Program Manager in front. |
| `live_7` Stop after review | Passed after the ticket-stamp fix: `Stopped before anything happened.` |
| `live_9` stop fence | Passing suite: last letter after Stop n=100 p50=12 p95=100 max=140 ms. An earlier suite this run missed at p95 120 ms. Isolated rerun p95 63 ms. Harness timing only. |
| `live_25` two Notepad identities | Two Untitled Notepad windows listed. The second preview identity moved left. The unchosen rectangle, text and selection stayed unchanged. |
| `live_26` preview correction | After a second look, only the corrected Notepad moved right. The abandoned token was refused. |
| `live_27` Stop between moves | First fixture stayed on the left half. The second place and a replay both returned `Stopped before anything happened.` |
| `live_28` process-kill cuts | Intent kill left the fixture at its start. Commit and receipt kills settled without a second move, then Undo restored the start rectangle. |
| `live_29` late stopped callback | After Stop, a later reviewed move completed. The delayed old callback returned Stopped and moved nothing. A provider test double was not used. |
| `live_30` elevated Notepad | Look and maximize both failed: `Notepad runs as administrator, so Vayu can’t control it.` The elevated rectangle stayed unchanged. |
| AX-06.3 monitors | One display only. The monitor-layout change was not run. |
| Other-user refusal | `query user` showed only `docker`. No other-user window was present. A second user was not created. |
| `live_31` UIA tree | Fixture process tree listed Add one enabled, Twin twice, Locked disabled, and Count 0. |
| `live_32` launch | Path request refused. `open_app` Notepad launched `notepad.exe` and one visible window. |
| `live_33` five study forms | live_33 placed fixture right and Notepad left for each form string. Halves matched. Essay caret stayed. Isolated essay foreground failed; full suite observed front=true. live_33 did not compare typed plan fields. |
| Plan-field recheck | Local `layout.request` and engine review compared all five S01 forms. Each parsed to browser right, notes left. Languages observed: en, te, en, hi, en. |
| `live_34` allowed place | Disallowed look refused. Allowed place moved the fixture once and did not type. No review request was opened. |
| AX-04.2 local typing | After positioning Notepad left, a later type request stayed `awaiting_confirmation` and dispatched no type job. Installed policy UI was not opened. |
| `live_35` pause before step two | First receipt survived. Stop then delivered the waiting place as `Stopped before anything happened.` The second fixture stayed unmoved. |
| AX-03.4 delayed adapter | After the first place was claimed, the task stayed `executing` and move counts stayed 0 until the visible result. |
| AX-09.3 provider wait | Reproduced. Cancel timed out after 2001.1 ms, and again after 10010.1 ms at the desktop 10 s timeout. The listener was `python.exe`. The old query later completed with OLD JOB TEXT. The new job received NEW JOB TEXT only. |
| AX-25.2 delayed provider | Reproduced. Note create timed out after 2002.0 ms, and again after 10002.1 ms at the desktop 10 s timeout. `/health` stayed 200. The listener was `python.exe`. Installed UI was not launched or measured. |
| Status correction AX-07.1 | Plan fields were compared separately from `live_33` rectangles. The row no longer says `live_33` parsed the forms. |
| Status correction AX-04.2 | Returned to `NOT_RUN`. A fresh installed decision was not observed. |
| Status correction AX-09.3 | Remains `NOT_RUN`. The delayed provider Stop case did not keep the old job stopped. |
| Status correction AX-06.4 | `BLOCKED`. Desktop switch is not a locked or protected UI observation. |
| AX-09.4 capture | Audiosrv Stopped; no audio endpoint listed. |
| AX-02.3 lazy and eager first use | Fresh Node processes: lazy vosk-browser import 71.5 ms, RSS 51.4 to 75.8 MB; eager import 45.8 ms, RSS 51.4 to 62.9 MB. Both fell back because `english.tar.gz` was absent. Default stays lazy. Reversible by a static import of `./local`. |
| AX-04.2 local review | After Notepad left and Paint right completed, type hello stayed `awaiting_confirmation` and dispatched no type job. Installed policy UI was not opened. Row stays `NOT_RUN`. |
| AX-09.3 independent timeout | Coordinator rerun: PID 8128 cancel ReadTimeout 2000.0 ms; PID 6692 cancel ReadTimeout 10010.7 ms. `/health` stayed 200. No research record during the wait. Old query later completed with OLD JOB TEXT. Backend lock held cancel. |
| AX-23.1 clean-cache rebuild | `dist` removed and `cargo clean` removed 7064 files, 2.9 GiB. `npm ci` resolved React 18.3.1, Vite 6.4.6, TypeScript 5.9.3, `@tauri-apps/api` 2.13.0. Cargo.lock tauri 2.13.1. CLI 2.13.1 rebuilt MSI and NSIS. Referenced dist assets were present. `english.tar.gz` absent. No expected inventory file. Clean-rebuild hashes differ from the earlier candidate. |
| AX-23.4 unsigned packages | Earlier candidate and clean-rebuild exe, MSI and NSIS were `NotSigned`. `staging/DEVICES.md` calls the 0.4.0 outputs test builds and says Windows publisher signing is unverified. |
| AX-25.1 harness Stop | Harness only. Retained misses p95 120 ms and p95 102 ms. Passing full suite p95 100 ms. Later harness rerun p95 83 ms. Installed Stop was not measured. |
| AX-25.3 resources | Throwaway engine PID 7932: idle handles 206 and 65.9 MB; after 20 complete notes 206 and 66.2 MB; after 10 cancelled tasks 216 and 67.0 MB; recovered sample stayed 216 and 67.0 MB. Row stays `NOT_RUN`. |
| AX-26.4 VM labeling | Machine class is Cloud Hypervisor. Parallel Windows rows use `windows-server-2022-vm`. No physical PC claim. |
| AX-28.3 shared proof | AX-09.1 and AX-25.1 share live_9 digest `4b47abb2be2f2be63552c360005beb9cf4c9e31ff14bb41448e89811470096f9`. That digest counts once. VERIFIED count remains 0. |
| AX-29.1 missing microphone | Audiosrv Stopped. Unit tests 18 passed, 37 ignored. Layout suite 74 passed. AX-09.4 stayed `BLOCKED`. |
| AX-30.3 package hashes | Earlier candidate exe `ecd89162801082e5f25e4dbef2fdb623586173d336d65fea4c78eba9c3b8d29f`, MSI `04c8d6fffb968bbd80d465725e52561fb1ee5237f02f413f9e0d84fe709435ca`, NSIS `20b41f84c7ad94f1363a6b3e18fb472f93e874f55e36d089a18c5bceffa88155`. Clean-rebuild exe `a157a70361a7500789b875703aba72e0de23668535f6eeffbd942240b381bcef`, MSI `ff602484369e049b58ee8a12f1510880196cc907d2f49b5b28277b8dda218d13`, NSIS `6873c947aff9d4778350f98b376725df681f881af5cfae70217bd3a34b19607f`. Debug APK `8c1329a7a38f305265d5a043d49ae7bcff4f410b2338b659d2038b6da173a9b7`. No approved candidate manifest. CI run 52691150434 hashes differ. Row stays `NOT_RUN`. |
| AX-30.4 readiness | Failed, blocked and unrun copies each recomputed to NOT READY. |
| Installed exe search | No installed Vayu executable, uninstall entry, Appx package or Start-menu shortcut. Historical hash `BE8ECAE7…` absent. Found copies were worktree or TEMP builds. |
| AX-26.1 install lifecycle | `BLOCKED`. MSI and NSIS install, upgrade, restart and uninstall were not run on this shared console. |
| AX-26.2 harness move | `live_34` allowed place moved the fixture and did not type. Installed setting absent. Row stays `NOT_RUN`. |
| AX-26.3 harness recovery | `live_17`, `live_28` and `live_35` passed. Isolated `live_6` failed twice: essay `front=false`. Installed setting absent. Row stays `NOT_RUN`. |
| AX-29.2 Android without handset | Compilation succeeded: 20 unit tests, 1 skipped, debug APK hashed. `adb` listed no device. APK not installed. `emulator.exe` absent. Lifecycle not run. Row `BLOCKED`. |

Isolated `live_6`, `live_7`, `live_8`, and the first essay-setup attempts failed with `the essay is not ready: front=false`. A newly opened fixture also left Program Manager in front, and `SetForegroundWindow` did not change that. The full `live.ps1` process later ran the essay cases successfully. Caret and focus preservation for same-title windows were not re-observed in the isolated `live_22`/`live_23` runs.

## Checkpoint · AX-08.1

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-08.1 lead A |
| Initial symptom and working control | `live_10` already reopened one saved move. Two reversible changes across a book restart were unrun. |
| Source and test locations | `live_16_restart_recovers_undo_for_two_moves` |
| Affected interfaces and counterpart owner | Native receipt store. Agent B service policy unchanged. |
| Steps and independent expected outcome | Place two disposable windows, reopen the saved record, review again, Undo both, inspect pre-task rectangles. |
| Actual observation and effect counts | Both windows returned to their starting rectangles. Repeat Undo reported already back and made no further move. |
| Evidence class and redacted artifact reference | LIVE harness. The complete installed app was not terminated. |
| Candidate revision and configuration | `02df2d544594cb61a3dc31f493bddf432f071332` |
| Finding, severity and affected scope | Harness restart recovered both Undos. Installed restart remains open. |
| Repair revision and independent retest | Watch re-arm is in `02df2d5`. Agent C has not independently observed this checkpoint. |
| Unresolved dependency and next executable action | Repeat on an authorized installed candidate. Do not replace the installed app from this branch. |
| Safe pause and rollback boundary | Revert `02df2d5` on this branch. Installed app unchanged. |

## Checkpoint · AX-08.2

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-08.2 lead A; J03 |
| Initial symptom and working control | `live_11` settled one unfinished receipt. Restart without a new instruction, plus replay, had not been recorded on this worktree. |
| Source and test locations | `live_11`, `live_17_restart_after_lost_receipt_does_not_move_again` |
| Affected interfaces and counterpart owner | Native receipt and window witness. Joint service store remains with B. |
| Steps and independent expected outcome | Mark the receipt unfinished after the window moved, reopen, check twice, refuse replay, then Undo once. |
| Actual observation and effect counts | Check reported moved and left the placed rectangle. Replay failed with `This action already ran once and won’t repeat.` Undo restored the start rectangle. |
| Evidence class and redacted artifact reference | LIVE harness store cut. Not a killed worker process. |
| Candidate revision and configuration | `02df2d544594cb61a3dc31f493bddf432f071332` |
| Finding, severity and affected scope | Harness settle did not duplicate the move. Two-store crash injection remains open. |
| Repair revision and independent retest | No new product change was required for this harness case. C has not retested. |
| Unresolved dependency and next executable action | Installed acknowledgement-loss cut after authorization. Joint observation with Agent B. |
| Safe pause and rollback boundary | Installed app unchanged. |

## Checkpoint · AX-24.1 support cuts

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-24.1 support A; lead B |
| Initial symptom and working control | Window target-change cuts after receipt or acknowledgement loss were unrun. |
| Source and test locations | `live_18`, `live_19`, `live_20` |
| Affected interfaces and counterpart owner | Native window identity and receipts. B owns the process-fault lab. |
| Steps and independent expected outcome | After a saved move, replace the window, move it after a lost receipt, or move it away and back after restart. Undo must not write a stale restoration. |
| Actual observation and effect counts | Replacement stayed put. A later move stayed put. After restart, away-and-back stayed put once watches were re-armed. |
| Evidence class and redacted artifact reference | LIVE harness on disposable windows. Not the 14L child-process matrix. |
| Candidate revision and configuration | `02df2d544594cb61a3dc31f493bddf432f071332` |
| Finding, severity and affected scope | Restart without re-arming watches restored an away-and-back window. Repaired in `02df2d5`. |
| Repair revision and independent retest | `live_20` passed after the repair. C has not retested. |
| Unresolved dependency and next executable action | `live_28` later killed isolated workers at intent, commit and receipt. B’s crash-injection matrix and an installed process-kill cut remain open. |
| Safe pause and rollback boundary | Revert `02df2d5`. Installed app unchanged. |

## Reconciliation

Parallel ledger `docs/parallel/native-ledger.csv` still has 2,339 assignment rows. Rows not listed below remain `NOT_RUN`. No parallel row is `VERIFIED`.

- IMPLEMENTED_NOT_VERIFIED: AX-02.3, AX-03.4, AX-04.1, AX-05.3, AX-06.1, AX-06.2, AX-07.1, AX-07.2, AX-07.3, AX-07.4, AX-08.1, AX-08.2, AX-08.3, AX-08.4, AX-09.1, AX-09.2, AX-23.1, AX-23.4, AX-24.1, AX-25.1, AX-26.4, AX-28.3, AX-29.1, AX-30.4, BX-044, BX-045, BX-047, BX-048, BX-049, BX-050, BX-051, BX-052, BX-053, BX-054, BX-055, BX-056, BX-057, BX-059, BX-060, BX-061, BX-062, BX-064, BX-066, BX-076, AT-042
- BLOCKED: AX-06.3, AX-06.4, AX-09.4, BX-024, BX-063, AX-26.1, AX-27.1, AX-29.2, AT-043
- AX-04.2 remains `NOT_RUN`. A local review request was observed. Installed policy UI was not opened.
- AX-09.3 remains `NOT_RUN`. Independent rerun cancel timed out at 2000.0 ms and 10010.7 ms while the local backend process held the delayed provider request.
- AX-25.2 remains `NOT_RUN`. Independent rerun note create timed out at 2011.0 ms and 10001.2 ms while that same backend process held the delayed provider request.
- AX-25.3 remains `NOT_RUN`. Recovered engine handles and working set stayed above the idle sample.
- AX-30.3 remains `NOT_RUN`. Clean-rebuild Windows hashes and the debug APK were recorded. No approved candidate manifest was present.
- AX-26.2 remains `NOT_RUN`. Harness `live_34` observed a permitted place. Installed Windows was not used.
- AX-26.3 remains `NOT_RUN`. Harness lost-receipt and partial-interruption cases ran. Installed S01 was not repeated.
- Counts: 45 IMPLEMENTED_NOT_VERIFIED, 9 BLOCKED, 2285 NOT_RUN, 0 VERIFIED
- Central `docs/ax-current.csv` unchanged
- Installed, physical, second-monitor, NVDA, TalkBack, microphone, emulator and other-user checks remain open
- AX-25.1 is recorded as harness timing only. Installed Stop latency remains open. Misses at p95 120 ms and p95 102 ms stay recorded.
- Joint client/service runs with Agent B were not started
- Full live suite passing rerun: 37 passed, 0 failed. `live_14` and `live_15` passed
- Release recommendation: **NOT READY**

## Wave 15 · native orb and pairing screen

Development build `desktop\src-tauri\target\release\vayu-desktop.exe`, SHA-256 `9CB7A37B0A01AF5273503067879DC4FF1303D20C4FC6FC365CF071514AF8FACF`, was launched and closed. The product was not installed. Engine PID 1244 stayed on `127.0.0.1:8420` and `/health` returned 200. Notepad and Calculator were not open. `live.ps1` was not needed. Pairing from the native window returned `Engine unreachable. Check the connection and refresh history.` Settings was not opened. No pairing key is recorded here.

| Check | Result |
| --- | --- |
| AT-041 | Still open. Native orb `Vayu floating control` was visible at 72x72 while `native.json` had `orb_visible` true. Settings enable then disable was not run. |
| AT-042 | `IMPLEMENTED_NOT_VERIFIED`. On the single 1024x768 display, drag moved the orb from right edge 944,624 to 8,244. Position stayed reachable. Reopen kept 8,244. No multi-monitor result. |
| AT-043 | `BLOCKED`. One display `DISPLAY2`. No live layout-change harness. Unit test `relocates_orb_when_secondary_monitor_removed` passed. No display-change event. |
| AT-044 | Still open. Orb `WS_EX_TOPMOST` was true while `orb_on_top` was true. Main window was not topmost. Expand and drag moved foreground to the orb. Always-on-top was not toggled from settings. |
| AT-045 | Still open. Expand, collapse and reopen changed native size 72x72 to 340x372 and back. State stayed `Not paired`. Command was disabled, so no draft was typed. |
| AT-003 | Still open. Development launch showed pairing, not a usable workspace. Relaunch showed the orb after 3565 ms. No screen recording. |
| AT-008 | Still open. Pairing screen switched to dark and stayed dark after reopen. Theme was restored to light. Principal screens were not opened. |
| AT-012 | Still open. Tab moved through Connect, Switch theme and Pairing key on the unpaired screen. Composer, settings, mode selector and modal were not reached. |

Window unit tests: 3 passed. Cargo compile of the test binary used the existing worktree target. Install-dependent AT-097, AT-153 and AT-207, multi-monitor AT-155, NVDA AT-158, and emulator rows were not retried.

## Next independent action

Agent C can inspect `b974b34a1735f17a06aa947786763287978f9d78` and this checkpoint. Remaining native work needs an authorized installed candidate on a disposable profile, a published expected inventory, a backend Stop path that can run while a provider request is waiting, an other-user session that already exists, a real lock screen, a microphone, a second monitor, a screen reader, or an Android runtime. Agent B owns that backend request lock. This branch did not edit backend service code. No current client endpoint returns an in-flight research id before `/research/query` finishes, so desktop client code was not changed.

## Interface proposal

Native move receipts remain on the Windows client. After restart, loaded receipts are watched again. A stale, replaced, or later-revised window still fails closed.

Agent B interface need, recorded and not implemented here: expose the in-flight research id before the provider returns, and keep cancel and other authenticated local requests reachable while a provider request holds the request lock. Existing `/research/query`, `/research/{id}` and `/research/{id}/cancel` routes stay until Agent B changes them. `ResearchPanel` sets `activeId` only after the query returns, so the desktop UI cannot cancel during the wait. The independent probe already had the id and cancel still timed out, so the backend lock remains the holding cause.
