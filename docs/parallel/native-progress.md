# Agent A · Native product

Private checkpoint on the isolated Agent A branch. The central AX ledger and historical ledgers were not changed. Release stays **NOT READY**.

## Snapshot

- Branch: `cursor/native-a-security-3c3f`
- Worktree: `C:\agent\worktrees\native-security`
- Common baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736` on `cursor/native-desktop-control-31a3`, targeting `vayu/private-voice` at `6ca196ed583eddee9a299c8ea0ffe3032bd6d433`
- Parent Agent A head: `4b458602cf602110efeb434aeb7ed0cbe46b52da` on `cursor/native-product-agent-a-3c3f`
- Tested product revision: `9cf7b39deb5f43ef30cd44a84b2c17ee200b0965`
- Documentation revision: this checkpoint commit, recorded after the product commit
- Runner: Windows Server 2022 VM, one interactive desktop, no microphone, no second monitor, no NVDA, no TalkBack, no Android device or emulator attached. `adb devices` listed no device.
- Toolchain observed this run: rustc 1.101.0, cargo 1.101.0, Node v22.24.0, Python 3.12.10, OpenJDK 21.0.13, Edge used as the browser executable
- Installed app: not replaced. Historical installed exe remains `BE8ECAE7158FE67D65CF8D7455A702C92DA15FFCCF36D486D6A8C5F268C7C413`. This security slice did not launch or replace an installed candidate.
- Live fixture windows were not started. Native live window tests were not run.
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking and closing still ask first
- Wake stays off. Earlier measurements remain 88% clean detection and 12% similar-phrase acceptance, below the 90% / 5% bar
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

Working tree matched product commit `96237e214068cb4c6ec0c55a8c4e58e420a79f12`. These are harness, unit, browser and package observations. They do not close the installed Study space cases.

| Check | Result |
| --- | --- |
| `cargo test` unit | 18 passed, 16 ignored |
| `desktop/src-tauri/live/live.ps1` | 16 passed, 0 failed |
| `live_15` away-and-back | Undo kept the fixture: `You moved Vayu Fixture after Vayu did. It stays as it is.` |
| `live_6` study layout | Notepad stayed after away-and-back. Vayu Fixture was put back. Typing stayed with the essay fixture. |
| `live_14` replacement | Place failed. Remaining original and replacement stayed where they were. |
| `live_9` stop fence | last letter n=100 p50=12 p95=59 max=132 ms. This is harness timing, not installed Stop certification. |
| `npm run build` | typecheck and Vite build passed |
| `desktop/session_state.mjs` with Edge | 17 cases passed, including current assistant states |
| Orb labels in Edge on `orb.html` | Idle, Listening, Thinking, Waiting for approval, Applying, Interrupted, Stopped, Offline, Failed. Expanded header showed Stopped. |
| Android `testDebugUnitTest` | 20 tests, 0 failures, 1 ignored (`EnginePairingTest.liveEngine`) |
| Debug APK | SHA-256 `8C1329A7A38F305265D5A043D49AE7BCFF4F410B2338B659D2038B6DA173A9B7`, 17724590 bytes, Android Debug signer. `adb devices` listed no device. APK was not installed. |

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

## Client security · pairing, HTTPS, pinning, session isolation

These are unit, mock-engine and browser stand-in observations. They do not close installed pairing, emulator or physical-device cases.

Baseline reproduction on `4b458602`, before the repair, using `EnginePairingTest` against local MockWebServer engines:

| Case | Observed before repair |
| --- | --- |
| Late 401 from the previous engine after a new pairing | `repository.paired()` became false |
| Late pairing reply from the previous engine | Next engine request sent `Bearer old` instead of `Bearer new` |
| Late command after forget and pairing again | New session list showed `alpha-secret` / `old-task` beside `beta-ok` |
| Second pairing conversation id | Both commands sent `session_id=primary_session` |
| Cleartext built-in URL `http://10.0.2.2:8420` | Pairing returned `UNREACHABLE` and sent nothing |
| Impostor CA, wrong address certificate, expired certificate | Existing tests still returned `UNTRUSTED` and `requestCount` 0 |

Repair in `VayuRepository.kt` and `CommandViewModel.kt` at `d3bfa5ca4277627ee9433411442cf03424b70f6c`:

- Engine switches cancel the previous client, bump a session epoch, and ignore a late 401 or pairing token from the old epoch.
- Pairing and engine changes start a new conversation id and drop late UI results from the previous generation.

A later independent rerun on `30fbadae` found one remaining same-engine case. After a successful pairing, a delayed `/permissions` 401 was held, `pair()` was called again on the same engine, then the 401 was released. `repository.paired()` became false. Not-yet-valid certificates, redirect refusal, and a refused re-pair already failed closed.

Repair in `VayuRepository.kt` at `c4fae9aab8a9b43eeb9054d5e4c20ed72a26aab9`: pairing now starts a new client session before the redeem request, so a late 401 from the previous pairing cannot clear the next token.

Retest after the later repair:

| Check | Result |
| --- | --- |
| Android `testDebugUnitTest --rerun-tasks` | 28 passed, 1 skipped (`EnginePairingTest.liveEngine`) |
| Same-engine late 401 after pairing again | passed after `c4fae9a` |
| Not-yet-valid certificate, redirect, refused re-pair | passed |
| Existing pin, hostname, expiry, impostor, cleartext and earlier isolation cases | passed |
| Desktop `npm run build` | typecheck and Vite build passed |
| Desktop HTTPS guard probe | `http://172.30.0.2:<port>` refused before fetch; loopback `POST /pair` was not redirected to that remote host |
| Headless Edge `session_state.mjs` stand-in | 17 passed, including late work from an ended session and a job after sign-out |
| Rust `cargo test` | 18 passed, 16 ignored live cases. Live suite was not run |
| Secret handling inspection | Android sources have no `Log.` calls; pairing key is not stored in desktop settings; `allowBackup=false` |
| Overlay and microphone denial | source checks only. No Android runtime was available to deny those grants |

A later check on `bb2f555` reran the desktop HTTPS probe: remote HTTP to `172.30.0.2` was refused before fetch, and a loopback redirect was not followed. A delayed desktop `/pair` aborted on `endSession()` and the late token was not used. Android pairing then returned `UPGRADE` for HTTP 426. After the PC was unreachable, a later pairing on a new mock engine succeeded.

`EngineEndpoint.parse` accepted `vayu://pair?engine=192.168.1.20:8443&ca=…&account=owner&code=…`. Accepting that link would have saved the extra field with the engine address.

Repair in `EngineEndpoint.kt` at `9cf7b39deb5f43ef30cd44a84b2c17ee200b0965`: a pairing link is accepted only when it carries exactly `engine`, `ca` and `account`.

| Check | Result |
| --- | --- |
| Android `testDebugUnitTest --rerun-tasks` after `9cf7b39` | 30 passed, 1 skipped |
| Pairing link with an extra code field | refused after the repair |
| Pair again after unreachable PC | passed |
| HTTP 426 pairing | `UPGRADE` |

## Other observed client work

- Desktop orb states now use the text labels Idle, Waiting for approval, Applying, Interrupted, Stopped and Failed. A live uncertain result maps to Interrupted. Browser observation only.
- Android `VoiceCaptureGate` ignores a cancelled capture generation. `CommandScreen` shows Listening, Thinking, Waiting for approval, Applying, Stopped, Failed, Interrupted, Offline and Idle. Unit tests passed. No device UI was observed.
- BX-024 stays PARTIAL. This machine has no microphone. Installed hide, minimize, restore, stop, exit and sign-in were not rerun.

## Reconciliation

Parallel ledger `docs/parallel/native-ledger.csv` still has 2,339 assignment rows. Rows not listed below remain `NOT_RUN`. No parallel row is `VERIFIED`.

- IMPLEMENTED_NOT_VERIFIED: AX-06.2, AX-08.2, AX-08.3, AX-09.1, BX-047, BX-048, BX-050, BX-066, AX-21.3
- BLOCKED: BX-024, AX-15.1, AX-15.2, AX-15.3, AX-15.4, AX-27.1, AX-27.2, AX-27.3, AX-27.4
- Central `docs/ax-current.csv` unchanged: VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18
- Installed, physical, second-monitor, NVDA, TalkBack, microphone, emulator and paired-device checks remain open
- Joint client/service runs with Agent B were not started
- Release recommendation: **NOT READY**

## Next independent action

Agent C can inspect `9cf7b39deb5f43ef30cd44a84b2c17ee200b0965` and this checkpoint. Remaining pairing, overlay-permission and revocation cases need an authorized Android runtime or paired Windows/Android devices. Installed desktop pairing was not rerun.

## Interface proposal

No shared service contract change. Native move receipts remain on the Windows client. Agent B keeps common authorization and planner schemas. A stale or replaced window still fails closed and asks for a new review.
