# Agent A · Native product

Product head `914b4ed684754414d077bc048a60488f242d03ae` returns focus to Command after keyboard Stop and lets Tab leave the expanded floating orb. Session-state passed 220. AX-11.1, AX-11.2, and R124.03 are `IMPLEMENTED_NOT_VERIFIED`. Release stays **NOT READY**.

The previous progress record remains below.

# Agent A · Native product

Product head `ed5a513eb56f831f2439c4d152b35bf55486ddea` keeps mode labels whole at 200 percent text on a 390 pixel stand-in. Session-state passed 218. AX-11.3 is `IMPLEMENTED_NOT_VERIFIED`. Release stays **NOT READY**.

The previous progress record remains below.

# Agent A · Native product

Product head `4fb6a41ffa34ff45a080ed9c66f17b951160d30f` rejects an unsupported speech model format and smoke-decodes a verified pack before activation. Session-state passed 218. EXEC-100 and EXEC-102 stay `NOT_RUN`. Release stays **NOT READY**.

The previous progress record remains below.

# Agent A · Native product

Product head `b44c7c569bf675210750e451e75e2cb2d01bcc85` names a missing tool grant as Permission required and keeps the narrow composer usable. Session-state passed 217. Release stays **NOT READY**.

The previous progress record remains below.

# Agent A · Native product

Product head `ee56b749cd4f04bcba91771acd8ac78fa706e242` shows model availability and the last successful check time. Session-state passed 214. R62.04 is `IMPLEMENTED_NOT_VERIFIED`. Release stays **NOT READY**.

The previous progress record remains below.

# Agent A · Native product

Product head `5a9ec651362fcb1519ddf2d43b152e8ab86394f9` offers Telugu as a display language with a complete desktop catalog. Session-state passed 213. The unchanged A2 EXEC-205 script passed on this product head. Native-speaker readability was not reviewed. Release stays **NOT READY**.

The previous progress record remains below.

# Agent A · Native product

Product head `ce722adde086ec03d40c7551edb0654c3c5bada9` lists the observed research wait stages and keeps Cancel available during a held search. EXEC-200 stays `NOT_RUN` because the research id still arrives only when the query finishes. Session-state passed 212. Release stays **NOT READY**.

The previous progress record remains below.

# Agent A · Native product

Product head `2a69fe773aabfabe674163c7d1a230e4dd658b70` offers 200% text scale and keeps approval, dismissal, and Stop reachable at that scale and a 320px viewport. Session-state passed 212. Ledger counts are unchanged. EXEC-205 remains open because Telugu display labels are not available. Release stays **NOT READY**.

The previous progress record remains below.

# Agent A · Native product

Product head `a16e55b12c7b3ff602acb5aefd9a59ad01f0fc5d` keeps the command draft editable during a held response, shows Stop, opens pending approval in a dialog, and migrates `vayu.settings.v0`. Session-state passed 211. Ledger counts are unchanged. EXEC-205 remains open because Telugu display labels are not available. Release stays **NOT READY**.

The previous progress record remains below.

# Agent A · Native product

Private checkpoint on the isolated Agent A recovery branch. The central AX ledger and historical ledgers were not changed. No parallel row is `VERIFIED`. Release stays **NOT READY**.

## Snapshot

- Branch: `cursor/native-product-agent-a-be14`
- Parent Agent A branch: `cursor/native-product-agent-a-3c3f` at `4b458602cf602110efeb434aeb7ed0cbe46b52da`
- Common baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736`
- Tested product revision: `449f26795fbfc7e8568e06ffdd370d2e7886a034`
- Documentation revision: this checkpoint commit, recorded after the product commit
- Runner: Windows Server 2022 VM, Cloud Hypervisor, one display `DISPLAY2` 1024x768, no microphone, no second monitor, no NVDA, no TalkBack, no Android device or emulator
- Firmware virtualization: False. A no-repository Ubuntu worker also had no `/dev/kvm`, no `vmx`/`svm`, and no Docker. No self-hosted workers were connected.
- Installed app: no previous Vayu install was present. This run installed the recovery NSIS candidate, observed it, uninstalled it, and reinstalled the final candidate. The installed copy is unsigned and was left installed and closed.
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking and closing still ask first
- Wake stays off
- Untouched: Agent B branch, `docs/ax-current.csv`, historical ledgers, merge, deploy, publish

## Recovered heads

- `origin/cursor/native-product-agent-a-3c3f` `4b458602cf602110efeb434aeb7ed0cbe46b52da`
- `origin/cursor/native-a-windows-3c3f` `0839c110c52ec185b32663f84ed8fa931313e486`
- `origin/cursor/native-a-android-3c3f` `0a30a7a0bb6e214ee4fb77b9d6060641e6ed7451`
- `origin/cursor/native-a-a11y-3c3f` `5efbaca416b7265bf2b6b12bdf184c0449c50e37`
- `origin/cursor/native-a-desktop-voice-3c3f` `3e9de9f1744dc4c8d51bd06e67247de9aa1f791c`
- `origin/cursor/native-a-security-3c3f` `1dc336e70722d21a153acbf15e59caf4ffb91845`
- `origin/cursor/voice-gates-model-3c3f` `cbee6ab0bbbfd0ca3925b5670a7befc75895b2eb`
- Agent B `origin/cursor/intelligence-backend-3fc5` `1ebdc4695f01339c213848f70b693e3cc552f6ad`
- `internal/agent-a-wave-checkpoint.md` was absent at recovery. Wave 15 was recovered from the Windows child checkpoint.

Validated child product commits were integrated onto this recovery branch. Child evidence-only commits were not replayed. Child branches were left intact.

## Repairs on this recovery

- Engine origin allowlist includes `https://tauri.localhost`. A disposable engine accepted that origin and denied `https://evil.example` with `origin_denied`.
- Android overlay policy stops the floating service when `SYSTEM_ALERT_WINDOW` is revoked. Unit coverage passed. No device or emulator observed the service stop.
- Desktop voice gates keep the stand-in recognizer and hide `english.tar.gz`.
- Native restart no longer depends on pairing again. The pairing key is still not saved. The Windows host stores the session token with DPAPI in `session.dpapi`, resumes it after restart, and deletes it on Disconnect.

## Observed this run

These are unit, browser, harness, package, and installed-VM observations. They are not physical-device results.

| Check | Result |
| --- | --- |
| `cargo test` unit | 20 passed, 37 ignored |
| Session-store unit | Ciphertext round trip passed. The saved file did not contain the plaintext token. |
| `desktop/src-tauri/live/live.ps1` | First full suite this delivery: 36 passed, 1 failed. `live_9` p95 was 108 ms. Gate stays 100 ms. Quiet rerun: 37 passed, 0 failed. `live_9` last letter n=100 p50=14 p95=83 max=170 ms. Harness timing only. |
| `npm run build` | typecheck and Vite build passed |
| `desktop/diamond_e2e.mjs` with Edge | Passed after one earlier 320px click timeout. The later reruns, including the rebuilt client, passed AT-014. |
| `desktop/session_state.mjs` with Edge | 17 passed after the Tauri stand-in answered `session_load` with no saved token |
| `desktop/voice_gates.mjs` with Edge | 22 stand-in cases passed. No microphone. |
| Android `testDebugUnitTest` | 54 tests, 0 failures, 1 skipped (`EnginePairingTest.liveEngine`) |
| Debug APK | SHA-256 `4D8B963A3063E9F3E30292EFF24A0E1FCACA51C225CB602FE2D942730033C894`, 17741033 bytes. `adb devices` listed no device. APK was not installed. |
| Release exe | SHA-256 `C904953D0F90076BE57070FB21F0A81844B1B2BD64084742719C71BCDB149EEC`, 52826112 bytes, NotSigned |
| MSI | SHA-256 `E87471774ACE21B408AB8778F2D5B11DCAA65BA631F73BD144079E69FDD86931`, 46112768 bytes, NotSigned |
| NSIS | SHA-256 `C7CFC959B1882DE05BF62A28B0248293EE74864BB93EF917D5D35060466306CB`, 45368189 bytes, NotSigned |
| Installed exe | SHA-256 `36EA90039DCB870C807713C76A936CAF26739DA15F6761A6B64329E62ACDCE09`, 52826112 bytes, NotSigned. The installer patches the copied executable, so this hash differs from the release exe. |

## Installed Windows observations

NSIS silent install wrote `C:\Users\Docker\AppData\Local\Vayu\vayu-desktop.exe`. Silent uninstall removed that executable.

On the pre-resume candidate, pairing from the installed window reached the workspace. Settings hid and restored the floating orb, and toggled always-on-top off and back on. After the orb was hidden, a process restart kept `orb_visible` false, kept position 944,624, and returned to the pairing screen. That restart then received `session_limit` because earlier disposable-engine sessions were still open. The engine was restarted to clear that disposable session table before the resume candidate was installed.

On `449f267`, the installed window paired, wrote a 302-byte DPAPI session file, and after a process restart opened the workspace without showing the pairing field. Disconnect removed the session file and returned to pairing. A later restart stayed on the pairing screen.

## Speech samples

Earlier on this recovery, the disposable engine listed `en`, `hi`, and `te`. English JFK transcription returned the documented sentence. Converted FLEURS samples of 20 Hindi clips and 20 Telugu clips returned non-empty transcripts. Those sample measurements are not the historical certification and are not microphone evidence. Eight MUCS Hinglish clips returned mixed-script text. Wake stayed off.

## Agent B interface

Agent B still owns the request lock. On `1ebdc46`, authenticated requests other than `/voice/transcribe` still wait on that lock, and research cancel still requires a stored record. This branch did not edit Agent B. `/research/query` still does not give the desktop an in-flight id before the provider returns, and `ResearchPanel` still sets `activeId` only after the query returns.

Needed from Agent B, not implemented here: expose the in-flight research id before the provider returns, store a cancellable record before that return, and keep cancel reachable while a provider request holds the lock.

## Remaining blockers

- Android runtime: no device, no emulator, firmware virtualization false, and the probed Ubuntu worker had no `/dev/kvm`
- Docker is absent on this VM and on the probed Ubuntu worker
- One display only. Multi-monitor layout change was not run.
- No microphone, NVDA, TalkBack, or second user session
- Real lock screen was not used. `live_7` used a desktop switch as a stand-in.
- Installed Study space, installed Stop latency, publisher signing, and physical Android lifecycle remain open
- Research cancel during a provider wait remains blocked on Agent B

## Module continuation

This continuation started from `15545af3e2d6541476aa8da484b68fcda4d6efb8`. The run event log still contains only the pull-request creation event. It contains no quota, timeout, or kill event. The earlier handoff ended while most parallel rows were still `NOT_RUN`.

Integrated after independent reruns:

- History search matches task text, summary, and timestamp. An unmatched search shows “No matching commands.” A task whose `account_id` differs from the signed-in account is hidden.
- Disconnect drops late task, reminder, permission, and session replies, and resets search, status filter, and private-preview hide.
- Voice gates: 42 stand-in cases passed, including separate Hinglish dictation and Escape stopping a held research wait. Wake stayed off. No microphone.
- Browser client: Hinglish is a separate speech-language option. `desktop/boundaries.mjs` passed denied capture, cancel, approval, undo, history filter, and logout.
- Security stand-in tests: `security_client.mjs` 8 passed, `security_native.mjs` 4 passed. Session-state suite: 17 passed on rerun. One earlier rerun failed the first case on a 5 second navigation timeout.
- Android unit tests: 80 tests, 0 failures, 1 skipped after overlay protection, encrypted session restore, overlay-grant explanation, follow-disconnect labeling, task restore, and Hide. Device behavior was not observed. The APK was not installed.

Integrated after the later independent reruns:

- Windows native recovery `08c0f30`: lock and secure-prompt hide the orb, look and Undo refuse off the user desktop, corrupt or leftover session files recover, and orb placement clamps, snaps, and records display identity. Unreadable `native.json` is set aside.
- Premium UI `f6e2e65`, `3a99ebb`, and `99dfed6`: keyboard orb use, text-scale and contrast repairs, and a 320px clamp that keeps the collapsed orb below the nav.

## Coordinator reruns after those integrations

| Check | Result |
| --- | --- |
| `cargo test --bin vayu-desktop` | 30 passed, 0 failed, 38 ignored |
| First full `live.ps1` on this continuation | 37 passed, 1 failed. `live_9` last letter p95 106 ms. Gate stays 100 ms. |
| Isolated command with an incomplete test name | Ran 0 tests. Not counted as a pass. |
| Quiet isolated `live_9` | Passed. last letter n=100 p50=9 p95=86 max=163 ms |
| Second full `live.ps1` | 37 passed, 1 failed. `live_9` p95 101 ms. Gate stays 100 ms. |
| Third full `live.ps1` | **38 passed, 0 failed**. `live_9` last letter n=100 p50=13 p95=63 max=173 ms. `live_36` passed on a desktop switch. |
| Diamond on the UI worktree `http://127.0.0.1:1420` | Passed, including AT-014 |
| Diamond on the rebuilt client `http://127.0.0.1:8080` | Passed, including AT-014 |
| 320px probe with saved orb `{x:16,y:16}` | Orb rendered at `{x:16,y:76}`. Assistant click hit the nav button. |
| `session_state.mjs` | First run failed the first case on a 5 second navigation timeout. Rerun: 17 passed. |
| `voice_gates.mjs` after the UI integration | 42 stand-in cases passed. Wake stayed off. No microphone. |
| Android `testDebugUnitTest --rerun-tasks` | 80 tests, 0 failures, 1 skipped |

The earlier coordinator full live run on the Windows worktree also missed `live_9` at p95 102 ms. Those misses stay recorded. Notepad and Calculator were closed before each live run. The workstation was not locked. The installed app was not rebuilt for these native changes. Real lock screen, second display, microphone, and Android device behavior were not observed.

## Agent B interface, rechecked

Agent B head is now `5f62b4450a99ac052b546a4565df558f579f47f8`. `query` still creates a research id and cancel flag, then stores `_records` only when the query returns. `cancel()` still raises `research_not_found` when the record is absent. The request lock still wraps authenticated routes other than the recording path. The desktop can abort its own wait. That does not cancel the provider. Agent B was not edited.

## Later continuation after `5f1245a`

Integrated only after coordinator reruns:

- `ea8e70f`: presentation mode masks private task history and the native orb preview. The Windows query uses `SHQueryUserNotificationState` and treats only `QUNS_PRESENTATION_MODE` as presenting. This VM reported `presentation_mode=false`. Real presentation mode was not entered.
- `9c5bd76`: Escape stops an in-flight research URL read and ignores a late preview.
- `5958d8b` and `0e1358b`: task-list restore retries a failed `GET /tasks`, and one live follow owns each in-flight task. The restore-only commit `8865b28` failed the coordinator rerun: 83 tests, 1 failure, 1 skip. The isolated disconnect test failed again at the unchanged 15 second wait. After the follow-ownership fix, the coordinator rerun passed.
- `859bcb9`: Escape and a new search abort an in-flight re-synthesize wait and ignore a late revision.
- `55eae74`: a late logout cannot clear a newer sign-in, and a mixed-account task list is not shown.
- `c042662` and `92bdf0d`: the in-page orb snaps to the chosen edge, and that edge stays in the settings object the app saves.

| Check | Result |
| --- | --- |
| `cargo test --bin vayu-desktop` after presentation detection | 32 passed, 0 failed, 38 ignored. One earlier full run failed `a_stop_request_ends_the_step` while voice gates were running. The quiet rerun passed. |
| `security_native.mjs` | 5 passed, including presentation masking. The stand-in now asks Vite to optimize the React client modules. |
| `session_state.mjs` | First integrated run failed the first case on the existing 5 second navigation timeout. Rerun: 17 passed. Timeout was not raised. |
| `voice_gates.mjs` | 47 stand-in cases passed. Wake stayed off. No microphone. |
| Android `testDebugUnitTest --offline --rerun-tasks` | 84 tests, 0 failures, 1 skipped |
| Diamond on rebuilt `http://127.0.0.1:8080` | Passed, including AT-014 |
| `orb_snap_persist.mjs` on the rebuilt client | First attempt never reached Conversation because pairing returned `session_limit` 429. The disposable engine was restarted. Pairing then returned 200 and the persistence check passed. |
| Windows live suite | Not rerun. Typing, click, Undo, and Stop paths were not changed. The 100 ms gate stays. |
| Installed app | Not rebuilt for these native changes. |

Agent B head is now `5f62b4450a99ac052b546a4565df558f579f47f8`. `cancel()` still looks up a stored record, and the live query stores that record when it returns. Agent B was not edited.

## Later continuation after `6be924f`

Integrated only after coordinator reruns on the worker trees:

- `f6001b2`: a complete leftover `native.tmp` is finished when `native.json` is missing, and recovered after an unreadable settings file is set aside. A readable committed file still wins.
- `55b79eb`: the orb window can call `orb_nudge` and `orb_drag_cancel`. Keyboard placement clamps and remembers the display. Cancel restores the drag origin. `orb_expand` can resize without taking focus.
- `71e3579`: a signed-out research search sends no empty bearer, redacts engine error secrets, and drops a result that arrives after sign-out.
- `29c642e`: native session save, load, and clear are serialized. A late clear cannot wipe a newer sign-in, and a late save cannot restore a signed-out token. `sessionAuthorization()` fails closed.
- `36a9f65`: a failed Android permission read no longer turns an existing Safety grant off, and a 401 during follow signs out without inventing completion.
- `7ef9d9b`: Voice settings map Hinglish through `engineSpeechCode`, the same Hindi pack dictation uses.
- `7d94210`: the collapsed native orb keeps a visible Stop while listening, and arrow keys call `orb_nudge`.

Coordinator follow-through `e4f900f`: Escape and pointer cancel call `orb_drag_cancel` and do not finish the drag as a snap. Research requests use `sessionAuthorization()`.

| Check | Result |
| --- | --- |
| Worker-tree `cargo test --bin vayu-desktop` on `8b00e1f` | 38 passed, 0 failed, 38 ignored. Isolated `a_stop_request_ends_the_step` passed 5 times. The Stop line itself was not changed. The unit test now creates the delayed ticket before Stop. |
| Integrated `cargo test --bin vayu-desktop` | 38 passed, 0 failed, 38 ignored |
| Worker-tree and integrated Android `testDebugUnitTest --offline --rerun-tasks` | 87 tests, 0 failures, 1 skipped. The 15 second follow-disconnect wait was not changed. |
| Worker-tree and integrated `voice_gates.mjs` | 50 passed. Wake stayed off. No microphone. |
| Integrated `security_client.mjs` | 13 passed |
| Integrated `security_native.mjs` | 5 passed, including presentation masking |
| Integrated `session_state.mjs` | First run failed only the first case on the existing 5 second navigation timeout. Rerun: 18 passed, including native-orb arrow keys, collapsed Stop, and Escape drag cancel. Timeout was not raised. |
| `hinglish_settings.mjs` on `http://127.0.0.1:1420` | Passed. The integrated `SettingsCenter.tsx` hash matches that client. A later run against `http://127.0.0.1:1421` showed `Engine unreachable` because that origin is not in the disposable engine CORS list. |
| Windows live suite | Not rerun. Typing, click, Undo, and the live Stop path were not changed. The 100 ms gate stays. |
| Native orb window, microphone, and installed app | Not observed. The installed app was not rebuilt. |

Android AT-306 inspection: `MainActivity.onStop()` already calls `stopVoice()`. Capture cannot stay active after the main window hides, so the overlay is not a listening surface. No notification Stop-listening action was added. AT-306 was not marked verified.

Agent B head is now `bee594b47e0b5dd65f8dc84c7d8a5e771138b2b9`. `cancel()` still looks up `_records` and raises `research_not_found` when the record is absent. The live query still writes `_records[rid]` after the provider work returns. Agent B was not edited.

## Later continuation after `7e5e144`

- `5bdafa0`: a successful `native.json` load deletes a leftover `native.tmp`, so a later unreadable committed file cannot revive stale settings. Coordinator `cargo test --bin vayu-desktop`: 39 passed, 0 failed, 38 ignored. The live suite was not rerun. The 100 ms gate stays.

Later worker commits were integrated only after independent reruns:

- `08fd70b`: a failed Android routines or memory read keeps the previously loaded list. Worker-tree and integrated `testDebugUnitTest --offline --rerun-tasks`: 88 tests, 0 failures, 1 skipped. The 15 second follow-disconnect wait was not changed.
- `0efc497`: a later task list that names a different account is ignored. Worker-tree and integrated `security_client.mjs`: 14 passed. Typecheck passed.
- `88eb65b`: Settings, Reset appearance only, and Approve plan use the existing display catalog. Independent UI-worktree checks: typecheck passed, session-state 18 passed, diamond passed on `http://127.0.0.1:1420`. Integrated sources match that worktree. Integrated typecheck and session-state: 18 passed.
- `1148044`: voice cancellation inspection recorded. No product change. Independent `voice_gates.mjs`: 50 passed. Wake stayed off.
- `0e3a8ac`: a keyboard orb place is stored as `orb_free` and is not snapped on hide, lock recovery, or restart. Worker-tree and integrated `cargo test --bin vayu-desktop`: 42 passed, 0 failed, 38 ignored. The live suite was not rerun. The 100 ms gate stays.

Integrated `session_state.mjs` first run after the account-list repair failed only the first case on the existing 5 second navigation timeout. The rerun passed 18. Integrated `security_native.mjs`: 5 passed.

Source inspection, not a native-window observation: the collapsed native orb Stop is labeled Stop listening, and `App.tsx` maps orb `stop` while Listening to `voice.end`, which finishes capture, while the in-page orb Stop calls `voice.stop`. AT-306 remains unverified.

Later:

- `6e973c8`: lock reveal grows an expanded panel from the saved collapsed anchor, so a right or bottom dock does not place the panel past the work area. Worker-tree and integrated `cargo test --bin vayu-desktop`: 44 passed, 0 failed, 38 ignored. The native orb window was not observed. A real lock screen was not triggered. The live suite was not rerun.
- `c78c492`: voice checkpoint records that product Disconnect and 401 `reset()` unmount `ResearchPanel`, and cleanup aborts the held research waits. Coordinator source inspection agrees: unpaired App returns the pairing screen, and `ResearchPanel` is mounted only in the paired tree. The worker's Edge hold observation was not independently rerun. No product code change. Voice gates were not rerun.

Later integrated after independent worker-tree reruns, then coordinator checks where noted:

- `3dd7004`: failed Android audit and security-status reads keep previously shown state. Worker-tree and integrated unit tests: 90 tests, 0 failures, 1 skipped.
- `754c866`: empty history stays bound to the signed-in account, and owner request errors redact the secret just sent. Integrated `security_client.mjs`: 16 passed. Typecheck passed.
- `f8584d3`: native orb Stop cancels listening, and the Inspector dump is hidden with private previews. UI-worktree session-state: 21 passed. Diamond passed on the 1420 client.
- `daeed90`: Windows inspection recorded no new hardware-independent native defect.

Integrated `session_state.mjs` after hiding the ignored `english.tar.gz` and waiting for recognition start: two runs each failed only the first case on the existing 5 second navigation timeout. The other 20 cases passed, including the new Stop and Inspector cases. A full 21-case pass was not recorded. Integrated `security_native.mjs` was not rerun after these commits.

Unfinished voice Speaking-phase work remains uncommitted on `C:\agent\worktrees\a-voice-be14` and was not verified.

## Pause

The user asked to pause. Resume details are in `internal/agent-a-pause-checkpoint.md`. Release stays **NOT READY**.

## Resume

The user asked to resume from `9cc9962`.

- Integrated `session_state.mjs` with Edge failed only the first case on the existing 5 second navigation timeout, then the rerun passed 21. The timeout was not raised.
- Integrated `security_native.mjs` passed 5.
- The unfinished playback Stop gate first failed because a stand-in voice object cannot be assigned to `SpeechSynthesisUtterance.voice`. The repaired gate keeps Edge's real local voices and records `speak` without starting audio.
- Without the product change, that gate failed while waiting for the Speaking heading. With the change, typecheck passed and integrated `voice_gates.mjs` passed 51. Product commit `89aba8a`. Wake stayed off. This is not microphone evidence.

Remaining display copy is still only partly localized. Device and native-window observations remain blocked. Agent B research cancel remains unimplemented on this branch. No parallel row is marked verified. Release stays **NOT READY**.

Later: the idle prompt, voice phase heading, Stop, Pause, Resume, and the in-page orb Stop, Voice, and Hide controls now follow the display catalog. English labels are unchanged. `npm run typecheck` passed. Integrated `session_state.mjs` passed 22, including the en-XA idle prompt. Integrated `voice_gates.mjs` passed 51. The rebuilt `http://127.0.0.1:8080` client passed diamond, including the en-XA overflow scan. Native orb chrome labels stay English. Other settings copy is still partly English. The ar-XA strings are layout-test catalog text, not a verified translation. Release stays **NOT READY**.

## Full-scope continuation from `0d4115d`

`docs/parallel/native-ledger.csv` still has 2339 rows. Agent A leads 1380: 1370 `NOT_RUN`, 8 `IMPLEMENTED_NOT_VERIFIED`, 2 `BLOCKED`. Those labels were not changed.

Agent B head is now `bd25b64bdef46f975f0f2206573e8707e6164917`. A live query stores a `running` record before provider work, and `cancel()` still requires that record. `/research/query` still returns the research id only when the request finishes. The desktop client has no in-flight id. This branch's engine still stores the record when the query returns. Agent B was not edited. This source read is not a live cancel observation.

The next packages are Windows runtime, Android lifecycle, voice control, remaining display copy, and security. Hardware blockers were not re-probed. Release stays **NOT READY**.

Later integrated work: S8 task and pairing client coverage, W7 failed place-save rollback, U7 settings headings, V6 research helper errors, and A7 blank pairing-token rejection. Coordinator reruns: security-client 34, cargo 50 passed and 38 ignored, Android 139 with 1 skip, session-state 22 after one first-case 5000 ms timeout, voice gates 56, diamond passed on the rebuilt 8080 client. Agent B head is now `3c22522`. The research query still returns the id only when the request finishes. No parallel row is marked verified. Release stays **NOT READY**.

Later integrated work: W8 keyboard-nudge window restore, S9 remaining client coverage, V7 empty research engine-error fallback, A8 pairing-token whitespace and length, W9 failed reset restore, S10 owner and stream coverage, and U8 remaining settings help and pairing labels. Coordinator reruns: security-client 40, cargo 52 passed and 38 ignored, Android 145 with 1 skip, session-state 22 after one first-case 5000 ms timeout, voice gates 57 after one earlier re-synthesize timeout and an immediate rerun, diamond passed on the rebuilt 8080 client. Agent B head is now `e1517e1`. The research query still returns the id only when the request finishes. No parallel row is marked verified. Release stays **NOT READY**.

Later integrated work: U9 remaining palette and field labels, A9 rejected stored-token conversation id, V8 voice-notice inspection, W10 failed expand window restore, and S11 rejected pairing key before sign-out. Coordinator reruns: security-client 43, security-native 5, cargo 53 passed and 38 ignored, Android 148 with 1 skip, session-state 22 after one first-case 5000 ms timeout, voice gates 57, diamond passed on the rebuilt 8080 client. Agent B head remains `e1517e1`. The research query still returns the id only when the request finishes. No parallel row is marked verified. Release stays **NOT READY**.

Later integrated work: U10 remaining header and palette mode labels, A10 surrounding-whitespace session tokens, V9 research-panel inspection, W11 failed orb show or hide, and S12 rejected returned pairing token. Coordinator reruns: security-client 44, security-native 5, cargo 54 passed and 38 ignored, Android 154 with 1 skip, session-state 22 after one first-case 5000 ms timeout, voice gates 57, diamond passed on the rebuilt 8080 client. Agent B head is now `d2507e2`. The research query still returns the id only when the request finishes. No parallel row is marked verified. Release stays **NOT READY**.

## Pause for transfer

The user asked to pause. Product head before this pause commit: `81d18b74b6544d3483adae35c872c85427fe577e`. Resume details are in `internal/agent-a-pause-checkpoint.md`.

Integrated in this wave: S13 security-client 45 on the security tree and the integrated tree; W12 cargo 55 passed, 0 failed, 38 ignored on the Windows tree and the integrated tree; U11 session-state 22 on the UI tree and again on the integrated rerun after one first-case 5000 ms timeout; A11 Android 159 tests, 0 failures, 1 skipped on the worker tree and the integrated tree; V10 voice gates 57 on the voice tree. Integrated voice gates and diamond were not rerun after U11. The 8080 client was not rebuilt for U11.

`docs/parallel/native-ledger.csv` still has 1370 Agent A `NOT_RUN` rows, 8 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. Those statuses were not changed. The next-step text on those 10 open rows now records the pause. No row is marked verified. Release stays **NOT READY**.

## Resume after the pause

The owner asked to resume. Work stayed on `cursor/native-product-agent-a-be14`. The pause head `610f8fe1946e80d689bbbed138b6028f26baf503` was confirmed before new product commits. Diamond 11 kit and master files were not present in the workspace, so this continuation used `docs/contract.txt`, the native ledger, and the Agent A checkpoints. Hardware blockers were not re-probed. The installed app was not replaced. Wake stayed off. The APK was not installed. Agent B was not edited. No ledger status was changed. No row is marked verified. Release stays **NOT READY**.

Resume checks and later packages:

- R1: integrated `voice_gates.mjs` passed 57 after the U11 query change. Wake stayed off. Stand-in recognition is not microphone evidence.
- R2: the rebuilt `http://127.0.0.1:8080` client passed diamond after U12, bundle `index-DCHaAmgf.js`.
- U12 `1b57cc82bc7e5d6f734bc30c7f7a5c06fd9063a0`: Show private previews, Type a command, history filters, the clear-history confirmation, and the remaining history empty states now follow the display catalog. English labels stay the same. Typecheck passed. Session-state passed 22 after one first-case 5000 ms timeout. The timeout was not raised.
- W13 `993215dbc745b5e2612bf7febe6a3b06b324ef91`: a failed restore show or hide puts the orb window back to the visibility it had and does not rewrite the saved visibility. Cargo: 56 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- A12 `e062b12467c924285d939447ffdaaa8f0ca7a27e`: a stored token that restore would reject is no longer kept as a reconnect token, and a rejected restore clears the saved session. Android unit tests: 159 tests, 0 failures, 1 skipped. The 15 second follow wait was not changed. APK was not installed. AT-306 remains unverified. Capture still ends in `MainActivity.onStop()`.
- V11 `54d7716d6c9a8e58f3af4505d8888c088c3c1724`: client-authored speech-failed sentences, including Pair again, Update Vayu, Engine unavailable, and the other client `ApiError` sentences, follow the display locale. English crash details stay as returned. Voice gates passed 58, including the new locale case. Wake stayed off.
- S14: inspection of `client.ts`, `native.ts`, and `session.ts` found no remaining fail-closed gap that needed new coverage. No product change. Typecheck passed. `security_client.mjs` passed 45. `security_native.mjs` was not rerun because product code did not change. `pairing_lifecycle.mjs` stayed unrun because `VAYU_TESTER_KEY` is unset.
- U13 `432bd734464ae3e7471192bd40dc88dd6a3e20f6`: remaining onboarding copy now follows the display catalog. The Skip onboarding accessible name stays the same. Typecheck passed. Session-state passed 22. Diamond passed on the rebuilt 8080 client, bundle `index-tkAkg2mq.js`.
- U14 `15d816a869fde44995334676292ccb8dc48c1bb6`: native orb chrome labels now follow the display catalog. English labels used by session-state stay the same, including Finish, Collapse, Approve, Command, and Stop listening. Typecheck passed. Session-state passed 22. Diamond passed on the rebuilt 8080 client, bundle `index-BZJ7wWGK.js`. Integrated voice gates passed 58 after U13 and U14. The native orb window was not observed.
- W14 `7bfa123739db4e9ad27243056c1f702142b68e67`: a failed settle or restore move no longer saves the place the window did not take. Cargo: 57 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- A13 `726ba573e87238dc508cdfffc3f28ce4d1391255`: restore coverage now checks that a leading-space or spaces-only stored token clears the saved session id. No further product change. Android unit tests: 159 tests, 0 failures, 1 skipped. APK was not installed.

Remaining hardware-independent work includes task-card actions other than Approve plan, in-page orb labels other than the catalogued Stop, Voice, and Hide controls, palette chrome, App notices, Android user-visible English, and native orb state labels that still come from `STATE_META`. Research cancel still needs Agent B. Last recorded B head remains `d2507e2`. `/research/query` still returns the research id only when the request finishes. Agent C acceptance is not claimed.

## Accelerator wave after `7c0bd66`

Product head `3cb1ab9b3b6979429d6812240166cd6cebd91a79`.

- Task cards: Run in Agent mode, Cancel, Approve plan, Verify current state, Put windows back, and Stop now work from the conversation card. Stop stays available while another request is in flight and posts `/tasks/{id}/cancel`. Listening Stop still does not cancel a running task.
- Floating orb: in-page and native state names follow the display catalog. The in-page orb offers Stop while thinking, planning, or executing. Native Stop while a command is in flight now posts cancel.
- Palette and App notices: chrome, disconnect confirmation, mode notices, and remaining App notices follow the display catalog. English labels used by current tests stay the same.
- Android: user-facing Compose controls follow `UiCopy` for `en`, `en-XA`, and `ar-XA`. Display language is selectable on Safety. ViewModel status and banner assertions stay English. Device observation remains blocked.
- Windows: a failed hidden place restore no longer shows the orb. Cargo: 58 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed.
- Android banners `fde08a8`: ViewModel and policy strings stay English. Command, pairing, safety, and floating-orb surfaces show the chosen display locale. Unit tests: 163 tests, 0 failures, 1 skipped. APK was not installed.
- Memory, PC control, and phone pairing `8135a00`: remaining labels follow the display catalog. Session-state passed 27, including memory labels restored to English. Diamond scanned memory.
- Windows `ac288a5`: a failed always-on-top restore is treated as an overlay restore failure. Cargo: 59 passed, 0 failed, 38 ignored. Live suite not rerun. `live_9` stays 100 ms. The native orb window was not observed. AT-044 stays `NOT_RUN`.
- Owner vault and remaining assistant chrome `3cb1ab9`: owner-vault, reminder, idea, and mode-help labels follow the display catalog. English labels used by current tests stay the same. Typecheck passed. Session-state first run hit the 5000 ms first-case timeout; the immediate rerun passed 27. The timeout was not raised. Voice gates passed 58. Security-client passed 45. Diamond passed on the rebuilt 8080 client, bundle `index-CU_yeMhi.js`. The owner vault itself was not opened in Diamond.
- Checks on the first accelerator commit remain: session-state 26, Cargo 58, Android 162. Later commits supersede those counts where noted above.
- Ledger: 17 Agent A rows remain `IMPLEMENTED_NOT_VERIFIED`. Agent A has 1353 `NOT_RUN`, 25 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. AT-013 stays `NOT_RUN` because screen-reader evidence was not collected. AT-041 and AT-042 stay `NOT_RUN` because the native orb window was not observed.
- Product `375fd4e`: tray labels and the PC-permission notice follow the display locale, a failed drag cancel stays retryable, and a failed Android security-status fetch returns null. Session-state passed 32. Security-client passed 45. Security-native passed 5. Voice gates passed 58. Cargo GNU: 61 passed, 38 ignored. Android unit tests: 164/0/1. The native tray and orb windows were not observed. The ledger was not changed. Agent A remains 1346 `NOT_RUN`, 32 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`.
- Product `4b7f010`: a failed memory wipe or Safety toggle stays visible, the playback sample follows the display locale, and a failed startup size does not show the orb. Session-state passed 32. Cargo GNU: 62 passed, 38 ignored. Android unit tests: 166/0/1. The native orb window was not observed. The ledger was not changed.
- After an environment reset, Cargo and the Android SDK were absent, so those suites were not rerun on `3cb1ab9`. The product changes after `ac288a5` and `fde08a8` are desktop catalog changes.
- Research cancel still needs Agent B. `/research/query` still returns the research id only when the request finishes. Agent C acceptance is not claimed. Release stays **NOT READY**.

## Continuous product completion

The rebuilt environment still lacks usable virtualization. Emulator, Docker, and hardware probes were not repeated. Product head `63afa8cd8f6c8deba7154c5c62c7bff347cbb67d` shows composer mode, model, and device status; searchable settings that do not list a secret-looking query; read-only Retry and Branch; no one-click Retry for a failed Agent action; a visible capability-read failure; and tray activity labels. Session-state passed 36. Security-client passed 45. Security-native passed 5. Voice gates passed 58 with wake off. Cargo GNU: 62 passed, 38 ignored. Typecheck passed. The native tray and orb windows were not observed. R02.09, R07.03, R08.03, R08.04, and R74.05 moved to `IMPLEMENTED_NOT_VERIFIED`. R33.05 stays `NOT_RUN`. Agent A now has 1341 `NOT_RUN`, 37 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The queue is `internal/agent-a-priority-queue.md`. Product `6673d9e` shows confirmation action, target, payload, and consequence, with Edit request and Cancel, and disables unavailable suggestions with a reason. Session-state passed 38. Security-native passed 5. Voice gates passed 58 with wake off. R07.06, R07.07, R14.01, R14.05, and R14.07 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1336 `NOT_RUN`, 42 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `3cf1bd1` labels user text, assistant output, and tool results separately. Session-state passed 39. R08.01 and R08.05 moved to `IMPLEMENTED_NOT_VERIFIED`. Product `783e2d4` parses Android confirmation target, payload, and consequence and drops secret-looking payload keys. Android unit tests: 167/0/1. The APK was not installed. Agent A now has 1334 `NOT_RUN`, 44 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. Evidence `a74f61f` checked model and capability tags, one task's planned-to-executed sequence, and Stop plus Edit on a running task. Session-state passed 42. R74.04, R13.01, and R08.07 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1331 `NOT_RUN`, 47 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `e995a11` adds Android Edit, Branch, and read-only Retry, and refuses a failed Agent retry. A failed desktop request keeps the draft. Session-state first run failed the first two cases on the existing 5000 ms timeout while Android tests were running; the immediate rerun passed 43. The timeout was not raised. Android unit tests: 168/0/1. The APK was not installed. R07.08 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1330 `NOT_RUN`, 48 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `3314e92` keeps a failed paired-device read and a failed diagnostics read visible. Session-state passed 44. R08.06 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1329 `NOT_RUN`, 49 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Evidence `bbc3eb2` checked keyboard submit and newline, discoverable shortcuts, completed versus executing status, and page plus scroll stability while a live task updated. Session-state passed 47. R06.04, R06.05, R07.05, and R08.08 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1325 `NOT_RUN`, 53 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `d3dd413` adds a settings path and Back controls, keeps an incomplete vault read from blanking the page, and keeps a non-list app read from blanking Permissions. Session-state passed 50. Security-client passed 45. Security-native passed 5. R06.01, R06.02, R06.03, R06.07, R06.08, R06.09, and R07.01 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1318 `NOT_RUN`, 60 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `998f40e` labels the header actions and clears a failed draft when Keep drafts on error is off. Session-state first run failed the first case on the existing 5000 ms timeout; the immediate rerun passed 51. The timeout was not raised. Security-native passed 5. R06.06 and R07.09 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1316 `NOT_RUN`, 62 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. R07.02 stays `NOT_RUN` because attachments were not checked. Product `64dba40` lets the composer choose a file, inspects only its name, type, and size, and removes it without storing the contents. Session-state passed 52. Security-client passed 45, including a signed-out attachment inspect that did not call the engine. R07.02 stays `NOT_RUN` because `/commands/stream` has no attachment field and the microphone was not observed. Agent A remains 1316 `NOT_RUN`, 62 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `7bcdeac` keeps a recognized draft unsent until the user sends it, and a later stand-in result does not replace an edit. Session-state passed 53. Voice gates passed 58 with wake off. R07.04 moved to `IMPLEMENTED_NOT_VERIFIED`. This is stand-in recognition, not microphone evidence. Agent A now has 1315 `NOT_RUN`, 63 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Evidence `16bb44f` kept a scrolled conversation in place while an Ask request showed Thinking and then the saved answer, and selected the task summary `Two notes are saved.` Session-state passed 55. R08.02 stays `NOT_RUN` because the held reply did not separately show a streamed partial. R08.09 stays `NOT_RUN` because screen-reader observation is blocked. Agent A remains 1315 `NOT_RUN`, 63 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `450156c` keeps a planned step visible when its decision is missing. Session-state passed 57. Ask sent mode ask and showed Read-only answers with no Approve plan button. Plan sent mode plan and showed Run in Agent mode, with no execute call. R12.01 and R12.02 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1313 `NOT_RUN`, 65 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `6385768` shows Policy-gated actions for Agent and keeps an Agent confirmation behind Approve plan. An Ask request whose stand-in result came back as Agent left the composer on Ask and did not send approve. A confirmation step without a proposal stayed visible. Session-state passed 58. Security-client passed 45. R12.03 and R12.06 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1311 `NOT_RUN`, 67 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Evidence `87749c8` delivered a stand-in stream phase `Executing` before the final task. The heading showed Executing, the saved answer was not yet visible, and scroll stayed put. Session-state passed 59. R08.02 moved to `IMPLEMENTED_NOT_VERIFIED`. This is stand-in stream evidence, not a live engine observation. Agent A now has 1310 `NOT_RUN`, 68 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `ea91fd5` shows backend task and step ids, created and updated times, the step states Pending, In progress, Succeeded, Failed, Canceled, Skipped, and Uncertain, and an unfinished notice when a completed result still has a pending step. Session-state passed 60. Security-client passed 45. R13.02, R13.03, and R13.09 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1307 `NOT_RUN`, 71 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `0811c94` labels elapsed time, hides stand-in token and password values, and keeps step rule details behind the Steps control. Session-state passed 61. R13.04, R13.05, and R13.06 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1304 `NOT_RUN`, 74 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Evidence `7d337df` kept task history visible while the page was Offline and after Paired returned. Product `b218aec` shows the stand-in audit id after Verify current state. Session-state passed 63. R13.07 and R13.08 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1302 `NOT_RUN`, 76 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `6e840c0` leaves Approve plan unfocused, sends the approval id, digest, and plan version only after a click, and disables Approve plan when the approval is expired or unbound. Session-state passed 64. Security-client passed 45. R14.02, R14.03, R14.06, and R14.08 moved to `IMPLEMENTED_NOT_VERIFIED`. Replay protection and server digest checks were not observed. Agent A now has 1298 `NOT_RUN`, 80 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `bc1dc76` invalidates the previous approval after a recipient edit. Session-state passed 65. Security-client passed 45. R14.04 moved to `IMPLEMENTED_NOT_VERIFIED`. Server invalidation was not observed. Agent A now has 1297 `NOT_RUN`, 81 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `c4cd009` shows the stand-in activity decision and hides secret-looking audit text. Session-state passed 66. R14.09 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1296 `NOT_RUN`, 82 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `ade8d39` keeps the nine settings sections reachable, keeps an incomplete provider read from blanking AI, persists Default mode and Theme mode across a browser reload, and confirms an appearance-only reset. Session-state passed 67. R15.01, R15.03, and R15.06 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1293 `NOT_RUN`, 85 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `a5edc9c` shows each preference setting's control and effect, separates device-local preferences from account memory, shows an unavailable Calendar reason, applies theme, text scale, and density immediately, and keeps older theme and default mode while clamping an invalid text scale. Session-state passed 68. R15.02, R15.04, R15.05, R15.07, and R15.08 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1288 `NOT_RUN`, 90 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `ab7c340` makes each of the 13 displayed settings toggles change an observable result, including mute, hands-free indication, noise-suppression capture, contrast, motion, telemetry status, and draft retention. Session-state passed 69. Security-client passed 45. R15.09 moved to `IMPLEMENTED_NOT_VERIFIED`. This is not native-window or microphone evidence. Agent A now has 1287 `NOT_RUN`, 91 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Evidence `1fa232d` checked Light, Dark, and System, OS theme retention, text scale, density, reduced motion, focus and selected states, appearance reload, and 130% overflow. Session-state passed 70. R16.01, R16.02, R16.03, R16.04, R16.05, R16.06, R16.08, and R16.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R16.07 stays `NOT_RUN`. Agent A now has 1279 `NOT_RUN`, 99 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Evidence `95d70c1` measured shell text, muted help text, and the selected settings button at or above 4.5:1 in light and dark, with high contrast off and on, and found no custom color input. Session-state passed 71. R16.07 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1278 `NOT_RUN`, 100 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `bd6f6b2` shows configured provider and model choices, stand-in latency, a connection check, and a redacted check message, and says API usage is not included unless a verified plan is reported. Session-state passed 72. Security-client passed 45. R18.01, R18.02, R18.04, R18.06, R18.08, and R18.09 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1272 `NOT_RUN`, 106 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `424a2fc` shows device Connected or Disconnected state, a stand-in pairing challenge, device revoke, separate account and local permission labels, and Dictate after Calendar was revoked. Session-state passed 73. Security-client passed 45. R19.02, R19.03, R19.04, R19.06, and R19.07 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1267 `NOT_RUN`, 111 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `50ef777` keeps the microphone capture status visible on every destination, refuses a secret-looking command before send, and checks privacy explanation, export, history clear, memory wipe, and consent withdrawal. Session-state passed 74. Security-client passed 45. R20.01, R20.02, R20.03, R20.05, R20.06, R20.07, and R20.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R20.04 and R20.09 stay `NOT_RUN`. Stand-in listening and the mic test are not physical microphone evidence. Agent A now has 1260 `NOT_RUN`, 118 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `1727acf` shows the onboarding workflow, speech explanation, provider status without a secret field, and a sample command that is not sent. Skip, Back, Finish, revisit, and local preference reset were checked. Session-state passed 75. Security-client passed 45. R05.01, R05.02, R05.03, R05.04, R05.05, R05.07, R05.08, and R05.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R05.06 stays `NOT_RUN` because an actual microphone signal was not measured. Agent A now has 1252 `NOT_RUN`, 126 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `6ffaf4e` schedules a reminder, shows timezone and due time, saves a new time, cancels, retries with the same idempotency key, separates completed and failed delivery, and says the window does not keep a cloud timer if the engine stops. A muted due alert shows Reminder sound is muted. Session-state passed 76. Security-client passed 45. R24.03, R24.04, R24.05, R24.06, R24.07, R24.08, and R24.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R24.01 and R24.02 stay `NOT_RUN`. Agent A now has 1245 `NOT_RUN`, 133 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `df34e95` asks which contact when a recipient is ambiguous, replaces a pending plan after confirmation, and says Stop cancels at the next safe checkpoint. An uncertain result shows verify and no Retry. Session-state passed 77. Security-client passed 45. R28.01, R28.02, R28.03, R28.04, R28.06, R28.07, R28.08, and R28.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R28.05 stays `NOT_RUN`. Agent A now has 1237 `NOT_RUN`, 141 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `b99b753` returns palette focus on Escape, follows an OS reduced-motion preference, and checks roles, keyboard order, dialog focus, 130 percent labels, focus contrast, status text, and a typed command. Session-state passed 78. Security-client passed 45. R21.01, R21.02, R21.03, R21.04, R21.05, R21.06, R21.07, and R21.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R21.09 stays `NOT_RUN` because assistive-technology observation is blocked. Agent A now has 1229 `NOT_RUN`, 149 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `688e914` keeps destinations and the composer reachable at phone, landscape, tablet, and desktop sizes, uses safe-area insets, formats reminder times with the display language, and keeps speech language independent of display language. Session-state passed 79. Security-client passed 45. R22.01, R22.02, R22.03, R22.04, R22.06, R22.07, R22.08, and R22.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R22.05 stays `NOT_RUN` because a soft keyboard was not observed. Agent A now has 1221 `NOT_RUN`, 157 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `2995803` keeps the owner vault off the assistant and off a user-role session, shows vault load status, and hides catalog, spend, and audit until advanced inspection. Session-state passed 80. Security-client passed 45. R74.06, R74.07, R74.08, and R74.09 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1217 `NOT_RUN`, 161 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `a9440c7` shows distinct credential states, a provider instruction, search, pagination, a duplicate warning, revoke confirmation, and retry after a refused save or disable. A user-role AI settings page showed no credential form. Session-state passed 82. Security-client passed 45. R62.01, R62.02, R62.03, R62.05, R62.06, R62.07, and R62.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R62.04 stays `NOT_RUN` because a real provider check was not observed. R62.08 stays `NOT_RUN` because screen capture was not observed. Agent A now has 1210 `NOT_RUN`, 168 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `df46405` shows task objective, context, checklist progress, skip reason, approval need, hardware need, and no estimate without a measured duration. Session-state passed 83. Security-client passed 45. R73.01, R73.02, R73.04, R73.05, R73.06, R73.07, and R73.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R73.03 stays `NOT_RUN` because there is no task pause and resume control. R73.08 stays `NOT_RUN` because ordered execution was not observed. Agent A now has 1203 `NOT_RUN`, 175 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Docs `f10825b` add `docs/user-quick-start.md` for Windows and Android, linked from the README. R51.01, R51.02, R51.04, and R51.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R51.05 stays `NOT_RUN` because current screenshots were not captured. Agent A now has 1199 `NOT_RUN`, 179 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Docs `a8aaed3` add `docs/capability-boundaries.md`. R02.01 and R02.06 moved to `IMPLEMENTED_NOT_VERIFIED`. R02.02 stays `NOT_RUN`. Agent A now has 1197 `NOT_RUN`, 181 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Docs `0ac7c18` record that Android still uses Kotlin Compose, desktop still uses Tauri Rust and React, and the engine still uses FastAPI. R02.02 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1196 `NOT_RUN`, 182 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Product `1b6f429` uses the shared visual tokens, the original wind mark, density tokens, reduced-motion stop, component states, and asset provenance. Session-state passed 84. Security-client passed 45. Android unit tests: 168/0/1. R03.01, R03.02, R03.03, R03.04, R03.05, R03.06, R03.07, R03.09, R04.01, R04.02, R04.03, R04.04, R04.05, R04.06, R04.08, and R04.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R03.08 stays `NOT_RUN` because translucent contrast was not measured. R04.07 stays `NOT_RUN` because duplicate component implementations were not audited. Agent A now has 1180 `NOT_RUN`, 198 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

## Virtualization recovery

Pause head `88a1f96` was confirmed. The rebuilt VM still reports firmware virtualization false. The Android emulator refused hardware acceleration, and `adb` listed no device. Android unit tests reran at 163/0/1. Cargo reran on the GNU toolchain at 59 passed and 38 ignored. Product head `963a84c044083b937b761b5a2a9ba888f8193673` shows missing provider, device, and unavailable-search states. Session-state passed 32 after one first-case timeout. Seven rows moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1346 `NOT_RUN`, 32 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Details are in `internal/agent-a-virtualization-recovery.md`.

## Nested virtualization rebuild pause

Product head `c854c26bc2d1d5d8ddd2b382269887bd9fd5a0d4`. Mode changes wait for a safe boundary. Session-state passed 31. Security-client passed 45. Voice gates passed 58. Diamond passed, bundle `index-BGmcYfVg.js`. The ledger was not updated after this product commit. Agent A remains 1353 `NOT_RUN`, 25 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Cargo and Android unit tests were not rerun. The full pause record is `internal/agent-a-pause-checkpoint.md`.

## Orb states

Product head `3352b9c3a8cbe9328c8a7b563916f0135559b425` labels in-page orb states and stops the idle pulse for reduced motion or a low battery. Session-state passed 87. Security-client passed 45. R11.02, R11.03, R11.06, R11.07, R11.08, and R11.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R11.01 and R11.05 stay `NOT_RUN`. Agent A now has 1161 `NOT_RUN`, 217 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The native orb window and a physical microphone were not observed.

## Native IPC

Product head `fa217ab497477a09c0e7c9b6c8c3bc18f80cce04` says which device will run a confirmed action, rejects a shell action and extra fields, and rejects path traversal and a symlink escape in the jail check. Session-state passed 86. Security-client passed 45. Cargo GNU: 64 passed, 38 ignored. R31.01, R31.03, R31.05, and R31.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R31.02 stays `NOT_RUN` because native authentication was not observed. R31.04, R31.06, and R31.07 stay `NOT_RUN` because no product file action calls the jail check. R31.09 stays `NOT_RUN`. Agent A now has 1157 `NOT_RUN`, 221 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

## Voice devices

Product head `2f7281e43b17a55e6f7f71b3ed1c4459ce41790c` stops the previous microphone stream when the input changes and says spoken replies use the system output. Session-state passed 87. Security-client passed 45. R17.04, R17.05, R17.07, R17.08, and R17.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R17.01 and R17.02 stay `NOT_RUN` because the device list and input switch used a stand-in device list, and output switching is unavailable on this playback path. R17.03 stays `NOT_RUN` because a real recording signal was not measured. R17.06 stays `NOT_RUN` because the processing label was not checked against an installed speech model. Agent A now has 1152 `NOT_RUN`, 226 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

## Audio capture

Product head `b875dee1210c680e3e19ba3cbbc6833e4c7db773` pauses dictation, resumes it, and releases the microphone on Stop and page hide. Session-state passed 88. Security-client passed 45. R25.01, R25.02, R25.03, and R25.07 moved to `IMPLEMENTED_NOT_VERIFIED`. R25.04, R25.05, R25.06, R25.08, and R25.09 stay `NOT_RUN`. Agent A now has 1148 `NOT_RUN`, 230 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The stand-in stream is not a physical microphone.

## Task titles, pins, archives, and export

Product head `8ba385315732c5761965add3e260d406b692c389` lets a task be renamed, pinned, archived, and exported. Session-state passed 111. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-Ds8HLWkX.js` is 193.18 kB. R100.01, R100.02, R100.03, R100.05, R100.07, R100.08, and R100.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R100.06 moved to `IMPLEMENTED_NOT_VERIFIED` because Assistant and Settings stayed current while a stand-in task updated. Agent A now has 1085 `NOT_RUN`, 293 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Engine execution order was not observed.

## Longer-work progress

Product head `d5ddb9ae99668ab367e0a854772c671a34912799` already showed streamed progress, the task checklist, and history across a transient disconnect. Session-state passed 116. R92.08 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1063 `NOT_RUN`, 315 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

## Blocked action explanation

Product head `d5ddb9ae99668ab367e0a854772c671a34912799` explains a blocked action and offers a read-only ask. Session-state passed 116. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-Dyow2s45.js` is 202.23 kB. R92.07 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1064 `NOT_RUN`, 314 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

## Task correction

Product head `2c6aec29d5f6a3c67e5f066a5de6733f33900821` lets a task be corrected without dropping the earlier request. Session-state passed 115. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-DmuzK58t.js` is 201.56 kB. R92.05 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1065 `NOT_RUN`, 313 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Engine follow-up handling was not observed.

## Concise task details

Product head `1db3f09686f4ec6e452f84117ed9072cae3a03a8` kept a completed task concise until Steps was expanded. Session-state passed 114. R92.04 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1066 `NOT_RUN`, 312 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

## Speech languages and mixed text

Product head `1db3f09686f4ec6e452f84117ed9072cae3a03a8` offers the speech languages, keeps mixed-language text as typed, and stops the palette from clearing a search typed as it opens. Session-state passed 114. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-BRHzmsCh.js` is 201.36 kB. R105.01, R105.04, and R105.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R105.09 stays `NOT_RUN` because multilingual voice was not observed. Agent A now has 1067 `NOT_RUN`, 311 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Spoken recognition was not observed.

## Research session sources

Product head `5478dee788cfc97cc54f2ea34db3bec3f70a0818` shows research session state, source read state, reversible pin and exclude, confirmation marks, and a source export. Palette Enter now uses the filtered action. Session-state passed 113. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-6owmQzse.js` is 201.10 kB. R103.01 through R103.09 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1070 `NOT_RUN`, 308 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Live retrieval was not observed.

## Structured answers

Product head `6b03321a041f64dbdff8e674fdc54d8d54505b74` shows prose, lists, tables, code, and equations, and copies code locally. Session-state passed 112. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-CuyqrazY.js` is 198.90 kB. R101.01, R101.02, R101.03, R101.05, R101.06, and R101.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R101.07 stays `NOT_RUN` because a rendering failure was not forced. R101.09 stays `NOT_RUN` because the Android SDK was not present and the client was not run. Agent A now has 1079 `NOT_RUN`, 299 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Live retrieval was not observed.

## Open answers and palette safety

Product head `e60ce0a54413376c735dedfac950e2d01f1a4862` opens a completed answer. Session-state passed 110. Security-client passed 45. The palette search found Settings, kept a disabled PC command explained, closed on Escape without running a highlighted command, opened Memory on Enter, and listed no vault secret control. R92.06, R99.01, R99.03, R99.05, R99.06, and R99.07 moved to `IMPLEMENTED_NOT_VERIFIED`. R99.09 stays `NOT_RUN`. Agent A now has 1093 `NOT_RUN`, 285 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Touch selection was not observed.

## Examples, filters, feedback, and privacy language

Product head `8cd00ff94dd15f5b8ce175c314be57d7d2d1f190` labels example categories, filters tasks by date and device, records structured feedback without free text, and says browser speech asks before audio may go to its speech provider. Session-state passed 109. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-CrmGHh3P.js` is 190.77 kB. R20.09, R92.03, R92.09, R99.02, R99.08, and R100.04 moved to `IMPLEMENTED_NOT_VERIFIED`. R92.06 stays `NOT_RUN`. Agent A now has 1099 `NOT_RUN`, 279 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The physical microphone and native shortcuts were not observed.

## Readable research citations

Product head `3cae919717bc0bc4e3708133f159e36cf2eb4f44` shows citations under a research answer, in the voice transcript, on a chat task, and in a saved brief. A javascript source stayed blocked. Session-state passed 108. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-DgLDoWmb.js` is 188.66 kB. R83.08 and R101.04 moved to `IMPLEMENTED_NOT_VERIFIED`. R92.06 stays `NOT_RUN`. Agent A now has 1105 `NOT_RUN`, 273 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Live retrieval and audible playback were not observed.

## Local retention and latency conditions

Product head `1260c07f24ac697cfdc56501fa7830d46a500391` says provider latency figures are provider-check latency reported by this engine. Session-state passed 107. Security-client passed 45. After stand-in dictation, a listed note, and a stand-in contact, browser storage kept only settings. Reload did not restore the transcript, and disconnect removed the contact and tool result from the page. R20.04 and R44.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R20.09 stays `NOT_RUN`. Agent A now has 1107 `NOT_RUN`, 271 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Engine retention and physical microphone capture were not observed. The latency figures came from the stand-in.

## Same prompt and missing capability

Product head `a37886b1337b09b4c72ef616580674329ce1fcf2` refuses an offline command and keeps the draft. Session-state passed 106. Security-client passed 45. The prompt open notes stayed read-only in Ask and waited for approval in Agent. A missing capability, microphone permission, and offline connection failed without executing. R12.09 and R31.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R34.05 stays `NOT_RUN`. Agent A now has 1109 `NOT_RUN`, 269 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Engine side effects and native connectivity were not observed.

## Stop, polling, and bounded activity

Product head `c2191c65d6ab93b677239b8e3481e3a24920fc06` keeps at most 100 activity rows. Session-state passed 104. Security-client passed 45. One browser sample showed the first phase in 55 ms and Stop in 41 ms. Idle polling stayed quiet, a running task polled, and a held command at 390px kept Working visible. R44.04, R44.05, R44.06, and R44.07 moved to `IMPLEMENTED_NOT_VERIFIED`. R44.01, R44.03, R44.08, and R44.09 stay `NOT_RUN`. Agent A now has 1111 `NOT_RUN`, 267 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. These are browser samples, not device budgets.

## Research query, providers, and narrow results

Product head `2e1cda5eb01e5a5adecca65b94298b94a2b29cf7` shows the searched query, distinguishes search providers, and keeps long source titles reachable at 390px. Session-state passed 102. Security-client passed 45. R83.04, R83.05, R83.06, and R83.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R83.08 stays `NOT_RUN`. Agent A now has 1115 `NOT_RUN`, 263 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Live retrieval was not observed.

## Research evidence and source links

Product head `9078a43b222f13f0e4a6fc777ec5907b3cadf4a5` shows checked claims, keeps research filters inside one sign-in, and refuses javascript source links. Session-state passed 100. Security-client passed 45. R64.01 through R64.06, R64.08, R64.09, R83.01, R83.02, R83.03, and R83.07 moved to `IMPLEMENTED_NOT_VERIFIED`. R64.07 stays `NOT_RUN`. Agent A now has 1119 `NOT_RUN`, 259 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Live retrieval was not observed.

## Contrast, hit targets, and local profile

Product head `a5e221a7a7794f78634f7dddc24793a93fa1daa5` keeps disabled and busy text on the secondary token. Session-state passed 97. Security-client passed 45. Android unit tests: 169/0/1, including the contrast token check. Light and dark text stayed at least 4.5:1, visible controls stayed hittable, and one Edge sample recorded 24 frames at p50 16 ms and p95 17 ms, heap 11999372 bytes, TaskDuration 0.03433 s, and ScriptDuration 0.015714 s. Production bundle `index-DfeFJg5s.js` is 182.73 kB. R03.08, R04.07, and R44.02 moved to `IMPLEMENTED_NOT_VERIFIED`. R44.01 and R44.03 stay `NOT_RUN`. Agent A now has 1131 `NOT_RUN`, 247 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Android device rendering, native windows, and representative-device startup were not observed.

## Mute, bridge, and engine binding

Product head `37077466873fcd42ec895df0a53bcacf02ba0cbe` refuses native navigation away from the app origin. Session-state passed 94. Security-client passed 45. Cargo GNU passed 69 and ignored 38. Muting stopped a stand-in capture, a browser page could not call the native bridge, and pairing refused a remote plain HTTP engine without contacting it. R33.06, R34.04, and R34.06 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1134 `NOT_RUN`, 244 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The physical microphone, native webview, and actual backend were not observed.

## Tauri command boundary

Product head `e921e557c1e7f21a3a8cd068ad2219766b9becf5` rejects unconstrained tray locale, command text, work-area size, drag point, and keyboard step, and limits the native connect policy to the local engine. Cargo GNU passed 68 and ignored 38. R33.01 and R33.02 moved to `IMPLEMENTED_NOT_VERIFIED`. R33.03 through R33.08 stay `NOT_RUN`. Agent A now has 1137 `NOT_RUN`, 241 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The native window was not launched.

## Frontend lint

Product head `bc4dd0d69e5b43b9624475e8baffdc16f7477b11` adds `npm run lint` and runs it from the desktop and native build workflows. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Typecheck and the production build passed. Bundle `index-C8tcpr-v.js`. Session-state passed 91 after two first-case 5000 ms timeouts were rerun without raising the timeout. Security-client passed 45. R49.01 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1139 `NOT_RUN`, 239 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Remote GitHub Actions were not triggered. The stricter React compiler hook rules were not left enabled.

## Recognition review

Product head `ed1e548655c9aca5ff141765b496f9ea37f042a6` labels partial and final recognition, shows confidence only when provided, and keeps an editable draft after a recognition error. Session-state passed 89. Security-client passed 45. R26.02, R26.04, R26.05, and R26.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R26.01, R26.03, R26.06, R26.07, and R26.09 stay `NOT_RUN`. Agent A now has 1144 `NOT_RUN`, 234 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Stand-in recognition is not a live speech observation. Evidence head `8548a401d1b4c8f2e5c482b01232f659de1e1d0b` refused browser speech and started no capture, then accepted it and started capture. Session-state passed 90. R26.06 moved to `IMPLEMENTED_NOT_VERIFIED`. R26.07 stays `NOT_RUN` because the browser speech provider was not observed. Agent A now has 1143 `NOT_RUN`, 235 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Evidence head `3e33a41c78a9b590f35fea949dcb1461d7c638c2` kept an expired session, a foreign account task, an offline device, and a revoked session closed. Session-state passed 91. R35.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R35.02 and R35.03 stay `NOT_RUN`. Agent A now has 1142 `NOT_RUN`, 236 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Server session enforcement was not observed. Docs head `9a78bd4bb0d590d154c3514dc9618bb5c3e90192` records install, uninstall, and permissions in the quick start. R33.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R33.08 stays `NOT_RUN`. Agent A now has 1141 `NOT_RUN`, 237 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. This branch was not installed. Production build on the desktop client passed: typecheck and Vite build. Bundle `index-C8tcpr-v.js`. `desktop/dist` was not committed. R49.01 stays `NOT_RUN` because no frontend lint command exists. Cargo GNU: 64 passed, 38 ignored. Android unit tests: 168/0/1, up to date. R49.03 moved to `IMPLEMENTED_NOT_VERIFIED`. The ignored live tests and the skipped Android test are not successful verification. Agent A now has 1140 `NOT_RUN`, 238 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

## Speech, revoke, and Android requirements

Product head `1ef8db7a3d26bd4150abcdcfef7e71ea47cba99f` queues speech by sentence, stops playback, keeps text readable when muted or when no local voice exists, shows device last-seen state, and asks before revoke. The quick start records minSdk 26 and targetSdk 35. Session-state passed 86. Security-client passed 45. Android unit tests: 168/0/1. R27.01, R27.02, R27.03, R27.05, R27.06, R27.07, R32.09, R35.06, and R35.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R27.04, R27.08, and R27.09 stay `NOT_RUN`. Agent A now has 1167 `NOT_RUN`, 211 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Audible playback and a phone install were not observed.

## Visual system and browser experience

Product head `1b6f429343b3883017d37be171400e178f25f676` uses shared visual tokens, the original wind mark, density, reduced motion, component states, and asset provenance. Session-state passed 84. Security-client passed 45. Android unit tests: 168/0/1. R03.08 and R04.07 stay `NOT_RUN`. Product head `de36845f612ebf2956daadec9f3aaf9f076092df` keeps browser chat and stand-in dictation available, labels missing native capabilities, keeps typing after microphone denial, and returns to pairing after reload or session expiry. Session-state passed 85. Security-client passed 45. R34.01, R34.02, R34.07, and R34.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R34.03, R34.04, R34.05, R34.06, and R34.09 stay `NOT_RUN`. Agent A now has 1176 `NOT_RUN`, 202 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The physical microphone, native tray, and actual backend were not observed.

## Demo labels, suggestions, device scope, recovery, and translation

Product head `141a942a2ad30315c2098a694de9a5b0b88a1213` labels simulated previews as demos, keeps Ask, Plan, Agent, and Research in one composer, offers enabled next actions, scopes palette PC actions to the selected device and active conversation, keeps a draft and partial answer after a display failure, and keeps names, numbers, and links on a translation request. Session-state passed 121. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-DuWnHi8z.js` is 204.44 kB. R34.05, R92.01, R92.02, R99.04, R101.07, and R105.02 moved to `IMPLEMENTED_NOT_VERIFIED`. R99.09, R101.09, and R105.09 stay `NOT_RUN`. Agent A now has 1057 `NOT_RUN`, 321 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Live model translation, native PC launch, and the Android client were not observed. The Android SDK was not present, so Android unit tests were not rerun.

## Translation terms, approval stages, and device choice

Product head `ca399c37de91b894affa4220cf295eadb523ef09` keeps quoted spellings and technical terms, shows proposal, accepted job, verified completion, receipt text, and uncertainty, and lets the user choose a paired device. Session-state passed 123 after one privacy-case timeout was rerun without raising the timeout. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-BiTWMl7W.js` is 206.16 kB. R105.06, R105.07, R114.01, R114.02, R114.03, R114.04, R114.05, R114.06, R114.08, R115.02, and R115.05 moved to `IMPLEMENTED_NOT_VERIFIED`. R114.07 stays `NOT_RUN` because dispatch did not prove the approved parameters stayed unchanged. R114.09 stays `NOT_RUN` because actual resulting state was not observed. Agent A now has 1046 `NOT_RUN`, 332 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The phone did not execute a command.

## Approved parameters and device revocation

Product head `2ee90010d8d1f83a6d25f4e390a44fe7f870dd6c` keeps approved parameters visible while a task executes and returns commands to this PC after the selected phone is revoked. Session-state passed 124 after one palette-scope assertion was rerun without raising the timeout. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-lx8QnsVT.js` is 207.28 kB. R114.07 and R115.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R114.09 stays `NOT_RUN` because actual resulting state was not observed. Agent A now has 1044 `NOT_RUN`, 334 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The engine did not prove the executed parameters.

## Browser preview separation

Evidence on product `2ee90010d8d1f83a6d25f4e390a44fe7f870dd6c`: a browser page kept chat, said native tray and PC control were unavailable, and could not invoke `pc_status`. Session-state had already passed 124. R34.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R34.03 stays `NOT_RUN` because the actual backend and scoped CORS were not observed. Agent A now has 1043 `NOT_RUN`, 335 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. No preview deployment host was observed.

## Task update notices

Product head `992a54ba9ed9b05efe38f0e75def630c8d9a7c10` shows an in-app notice for completion, blockers, and required decisions, and Privacy can turn that notice off. Session-state passed 125. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-CikTtvwq.js` is 208.10 kB. R117.01 moved to `IMPLEMENTED_NOT_VERIFIED`. R117.02 and R117.03 stay `NOT_RUN`. Agent A now has 1042 `NOT_RUN`, 336 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. OS notifications and a locked screen were not observed.

## Unchanged failure notices

Product head `d57be69b385b4fab4ba42804d70ad03addab8c3d` does not raise another in-app notice when the same failed task returns unchanged. A different failed task does raise a new notice. Session-state passed 126 after one privacy-case timeout was rerun without raising the timeout. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-BycIi5R5.js` is 208.43 kB. R117.02 moved to `IMPLEMENTED_NOT_VERIFIED`. R117.03 stays `NOT_RUN` because a locked screen was not observed. Agent A now has 1041 `NOT_RUN`, 337 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. OS notifications were not observed.

## Private, quiet, and reopenable notices

Product head `3794c5278b0fd775530d2bc35cf11d7ef1c42965` keeps private and presentation notices free of the task title, lets Do not disturb and muted completions stay silent, says OS delivery is not verifiable, and reopens the exact task. Session-state passed 127 after one scroll assertion failed and passed on the scroll-restore fix. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-Crg6HXoq.js` is 210.41 kB. R117.03, R117.05, R117.07, R117.08, and R117.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R117.04 stays `NOT_RUN` because OS permission settings were not observed. R117.06 stays `NOT_RUN` because cross-device synchronization was not observed. Agent A now has 1036 `NOT_RUN`, 342 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A locked OS screen was not observed.

## Permission inventory

Product head `30bff22a88f8dcbdad0d508597b36a7aad67edc7` lists data sources, integrations, tools, and devices, and shows each permission's source, scope, writes, and external communication. Review Calendar did not change a grant, and revoking Calendar sent the permission update. Session-state passed 128. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-CTL_fEaA.js` is 212.73 kB. R118.01, R118.02, R118.03, and R118.08 moved to `IMPLEMENTED_NOT_VERIFIED`. R118.04 stays `NOT_RUN`. Agent A now has 1032 `NOT_RUN`, 346 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Engine enforcement of those scopes was not observed.

## Permission disconnect

Tested head `00cba9818dd50b631d3011afe061f7c3bd1f56fa` on product `30bff22a88f8dcbdad0d508597b36a7aad67edc7`. Disconnect from the permission inventory returned the pairing form and removed Calendar. Session-state passed 128. R118.04 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1031 `NOT_RUN`, 347 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Engine denial after revocation was not observed.

## Microphone indicator and offline speech limit

Product head `c3df8db8fc15f2a7a497871f5124a21cccff9a2f` keeps the microphone capture indicator and adds the voice-settings sentence that offline transcription does not mean offline reasoning or offline text-to-speech. Session-state passed 128. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-BE-usoGU.js` is 212.79 kB. R134.02 and R134.09 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1029 `NOT_RUN`, 349 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

## Local transcript deletion

Product head `ab5434d24e1578f54131033de321eebbc423031c` deletes a recognized transcript without clearing conversation history. Session-state passed 129 after two recognition assertions failed because the new button changed the status text, then passed after the review sentence stayed in its own span. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-_MuhYhG1.js` is 212.96 kB. R134.05 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1028 `NOT_RUN`, 350 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

## Separate text reasoning consent

Product head `85bf198aa797f90cc43720619cc84b052320ca03` asks before the first send of text to the engine. Declining kept the draft and sent no command. The prompt said the consent is separate from microphone audio consent. Session-state passed 130. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-CmLLbEkO.js` is 213.08 kB. R134.03 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1027 `NOT_RUN`, 351 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone and a live model were not observed.

Product head `f2af80a4bcff6d00bff6f44fbf9415a4c9e5b261` shows separate session measurements and says they are not production latency. Session-state passed 131. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-CwqHo1to.js` is 215.64 kB. R121.01, R121.03, R121.04, and R121.09 moved to `IMPLEMENTED_NOT_VERIFIED`. R121.02, R121.05, R121.06, R121.07, and R121.08 stay `NOT_RUN`. Agent A now has 1023 `NOT_RUN`, 355 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. Speech recognition and text-to-speech start were not sampled.

Product head `46ae4389896db8ac1511f73ead57855cebc46d5b` keeps recordings unuploaded by default and hides file paths, raw text, and speaker identifiers in diagnostics. Session-state passed 132. Security-client passed 45. Production bundle `index-tIDTUCUR.js` is 216.06 kB. R134.04, R134.06, and R134.07 moved to `IMPLEMENTED_NOT_VERIFIED`. R134.01 and R134.08 stay `NOT_RUN`. Agent A now has 1020 `NOT_RUN`, 358 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone and a verified local speech engine were not observed.

Product head `ad2d2098b5a034cfe99f1456fab771abd9bb5a21` shows first partial latency and final transcript latency separately. Session-state passed 133. Security-client passed 45. Production bundle `index-C2mju3bD.js` is 216.72 kB. R135.01 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1019 `NOT_RUN`, 359 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed. Recognition used the stand-in.

Product head `60d4a45bbb91910b6ea4da4eb613b9f707e4300a` keeps the draft and offers browser speech after local speech fails. Session-state passed 134. Security-client passed 45. Production bundle `index-86igPMqT.js` is 217.06 kB. R135.08 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1018 `NOT_RUN`, 360 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A verified local engine was not observed.

Product head `ddf8c4952c0c7d8f599d12119848f635a5810b24` reports recognition p50 and p95 against a local budget. Session-state passed 135. Security-client passed 45. Production bundle `index-CwXNxVCp.js` is 218.74 kB. R135.07 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1017 `NOT_RUN`, 361 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. One stand-in sample is not a production result.

Product head `aa335765be231a574bfb6a6a7cf557258d6bdc6c` shows distinct capture states and keeps the final transcript editable. Session-state passed 136. Security-client passed 45. Production bundle `index-BUiXzYU1.js` is 219.23 kB. R129.01 and R129.04 moved to `IMPLEMENTED_NOT_VERIFIED`. Agent A now has 1015 `NOT_RUN`, 363 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed. Recognition used the stand-in.

Product head `10a449bff21c0d5252287222a532270402ecafb8` shows the silence policy and distinguishes a manual stop from a finished dictation. Session-state passed 137. Security-client passed 45. Production bundle `index-DXq0SBqL.js` is 219.83 kB. R129.05 and R129.06 stay `NOT_RUN` because silence finalization was not observed. Agent A remains at 1015 `NOT_RUN`, 363 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

Product head `7318455f8e8e1faf05ac5b2ae43bf7670dcedb87` shows recognition session and sequence, replaces partial text, discards a late result, and keeps capture closed until microphone permission and Dictate. Device rows hide identifiers. Settings search moves focus to the matched control. An empty pairing submit shows an inline error. Session-state passed 142. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-Ddp7AZh_.js` is 222.37 kB. Promoted: R97.05, R97.06, R98.05, R124.05, R128.02, R128.09, R129.02, R129.03, R129.07, R129.08, R130.01, R130.06, R130.07, R130.08, R133.08, R140.03, R141.05, R141.07, R154.03, R155.05, R155.09. Left `NOT_RUN`: R128.08, R129.05, R129.06, R129.09, R130.02, R130.05, R133.07, R133.09, R140.08, R140.09, R154.01, R154.07. Agent A now has 994 `NOT_RUN`, 384 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed. Recognition used the stand-in.

Product head `856e9adeaff90d8e0d726d5464620026daf0d02a` shows recent tasks and action examples on the assistant home, lists reset effects before the confirm, and keeps a private summary out of speech while private previews are hidden. Session-state passed 143. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-DADaebRZ.js` is 223.23 kB. Promoted: R97.01, R97.03, R97.07, R97.09, R124.04, R141.08, R154.02, R154.04, R154.09. Left `NOT_RUN`: R97.04, R155.02, R155.07, R155.08. Agent A now has 985 `NOT_RUN`, 393 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

Product head `791e127a2e57b8d3fe3755c978ee6ae6cfae2d52` keeps settings versioned and scoped to the signed-in account, shows loading instead of a false empty list, distinguishes running work from pending approval and suggestions, and keeps task ids and timestamps canonical under locale display. Session-state passed 145. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-DYp0tTUV.js` is 225.88 kB. Promoted: R11.01, R97.02, R97.04, R97.08, R98.03, R98.06, R154.01, R154.07, R154.08, R155.01, R155.06, R155.07. Left `NOT_RUN`: R17.06, R62.04, R73.08, R98.01, R133.07, R141.01, R141.02, R154.05, R155.02, R155.08. Agent A now has 973 `NOT_RUN`, 405 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical device and a screen reader were not observed.

Product head `b47c1cbe122c5ea18cdd4f42de2058e0ce5c45a8` isolates code and numbers in answers and stops capture when the document is hidden. Session-state passed 146. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-BzNtOwbs.js` is 226.32 kB. Promoted: R133.07, R155.02. Agent A now has 971 `NOT_RUN`, 407 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

Product head `28109ac1653a37ed961180c3e3d3a17b9ce6e4db` wraps Telugu and Hindi answers, keeps a failed draft, and keeps duplicate device names separate. Session-state passed 147. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-BL2P1k0Z.js` is 226.84 kB. Promoted: R17.06, R27.09, R101.09, R105.09, R130.05, R140.09, R155.03, R155.08, R158.08. Left `NOT_RUN`: R26.07, R62.08, R98.01, R98.04, R98.08, R105.08, R121.06, R124.01, R124.06, R140.08, R141.02, R141.04, R158.05, R158.07. An in-flight Cancel click did not show the interrupted notice in a held stand-in request, so cancellation rows stayed open. Agent A now has 962 `NOT_RUN`, 416 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

Product head `5e238ea7d6a54169ede6546495c3a4339fe95eff` stops a held command on Cancel, keeps the draft, and ignores the late result. Session-state passed 148. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-CbmxHvS-.js` is 226.95 kB. No rows were promoted. R158.05 stays `NOT_RUN` because timeout propagation was not observed. R121.06 stays `NOT_RUN` because backpressure was not observed. Counts stay 962 `NOT_RUN`, 416 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

Evidence head `e014fe5c6fac06cb0cff884ba0be11d98ddb0d47` observed Send disabled, pressed, and keyboard-focus states. Session-state passed 149. Promoted: R98.01. R141.02 stays `NOT_RUN` because not every core desktop action was operated by keyboard. Agent A now has 961 `NOT_RUN`, 417 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

Product head `20944b7ddbda6ebb23812620f1387cf2153f3fbc` keeps keyboard focus on Dictate, times out a held command, and stops microphone tracks on permission revocation and page hide. Session-state passed 153 on the immediate rerun. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-DQpm7VxX.js` is 227.91 kB. Promoted: R26.07, R73.08, R121.06, R128.08, R130.02, R140.02, R140.08, R154.06, R158.05, R158.07. R141.02 stays `NOT_RUN`. Agent A now has 951 `NOT_RUN`, 427 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

Product head `0a33d9d58de67c974b853ff627b416f4aea6b2d7` lists engine speech packs, collapses extra recognition spaces, interrupts playback when dictation starts, and reports clipping without a quality claim. Session-state passed 154 on the immediate rerun. Security-client passed 45. Production bundle `index-88STPEyd.js` is 229.06 kB. Promoted: R26.01, R28.05, R127.01. R25.05 and R127.07 stay `NOT_RUN`. Agent A now has 948 `NOT_RUN`, 430 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

Product head `409d283769907ccb70614c8d97898586315eba69` asks before local English speech, reports WebAssembly and SIMD, removes an unused pack only when idle, and ends dictation after silence separately from a manual stop. An unsupported runtime still reaches listening. Session-state passed 156. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-B6CXo33N.js` is 231.08 kB. Promoted: R25.05, R98.04, R127.07, R127.08, R129.05, R129.06, R133.01, R133.06, R133.09. Left `NOT_RUN`: R25.04, R25.06, R98.02, R128.05, R158.04. Agent A now has 939 `NOT_RUN`, 439 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

Product head `41a556e109b7d6d730e78ab34722deba375f723f` shows a bounded microphone meter, fills a sample command without sending, reports a missing or disconnected microphone, masks the command while private previews are hidden, and keeps one in-flight command. Session-state passed 157 on the immediate rerun. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-DlECgtQr.js` is 232.39 kB. Promoted: R05.06, R11.05, R25.08, R25.09, R62.08, R124.06, R128.06, R141.04, R158.03. Left `NOT_RUN`: R17.01, R17.02, R17.03, R98.02, R98.07, R98.08, R124.01, R158.04. Agent A now has 930 `NOT_RUN`, 448 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

Product head `9e45a4afa0eedf5e8b6810d4359bcbc23956aeda` restarts capture after a device change, shows the capture format, and keeps keyboard movement after a cancelled orb drag. Session-state passed 158. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-ntIUx5Yk.js` is 233.06 kB. Promoted: R25.04, R98.07, R124.01, R128.07. Left `NOT_RUN`: R17.01, R17.02, R17.03, R98.02, R98.08, R99.09, R158.04. Agent A now has 926 `NOT_RUN`, 452 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

Product head `c857cab94cc831604300fa2dcc41865e36c095ff` names speech pack size before consent and removes filter and animation under reduced motion. Session-state passed 159. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-xGD1PoCb.js` is 233.27 kB. Promoted: R98.08, R127.02. Left `NOT_RUN`: R98.02, R99.09, R158.04, R25.06, R128.04, R128.05. Agent A now has 924 `NOT_RUN`, 454 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

Product head `7f979f45056bff0a520f9da59ba70d7d89ce248f` bounds microphone frames, resamples engine capture to 16 kHz mono, rejects non-finite samples, and stops when the frame buffer is full. Session-state passed 161 on the immediate rerun after one privacy-withdrawal miss. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-BrOQ4joc.js` is 235.49 kB. Promoted: R25.06, R128.03, R128.04, R128.05. Left `NOT_RUN`: R98.02, R99.09, R158.04. Agent A now has 920 `NOT_RUN`, 458 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

Product head `0ca1d484e5a148a605b2fd132f790e81a4898643` keeps orb and assistant capture states aligned and records that local speech does not require cross-origin isolation. Session-state passed 162. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-D_kn2Uf_.js` is 235.73 kB. Promoted: R129.09, R133.04. Left `NOT_RUN`: R98.02, R99.09, R133.02, R133.03, R133.05, R158.04. Agent A now has 918 `NOT_RUN`, 460 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The native orb window was not observed.

Product head `84c5aa4e1d44bbbe857b360546b6f35b1b7b33bc` enlarges setting checkboxes to 44 by 44 and checks more adjacent mobile controls. Session-state passed 162. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-DeBYjrK_.js` is 235.73 kB. No row moved. R98.02 stays `NOT_RUN` because suggestion buttons and every settings control were not gap-checked. Agent A now has 918 `NOT_RUN`, 460 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

Product head `27b48f164b362dcec3541d79e216a90e6221a643` spaces adjacent settings controls so a gap tap does not activate a neighbor, and checks mobile targets and gap taps across the main destinations. Session-state passed 162. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-SztcgdWC.js` is 235.73 kB. Promoted: R98.02. Left `NOT_RUN`: R99.09, R141.02. Agent A now has 917 `NOT_RUN`, 461 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical phone was not observed.

Product head `d8071398270aa6a789e41339ca0c8b4cc422239e` verifies the pinned English speech pack, resumes a partial download, and reuses the loaded model. Session-state passed 164. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-CNAluOKc.js` is 246.88 kB. Promoted: R126.01, R126.03, R126.04, R127.03, R127.04, R127.05, R127.09, R133.02, R133.03, R134.01, R158.04. Left `NOT_RUN`: R126.02, R126.05, R126.06, R126.07, R126.08, R126.09, R127.06, R133.05. Agent A now has 906 `NOT_RUN`, 472 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

Product head `570748dd51ec898c303a625731f0975cf9ae90fc` keeps the previous speech pack until a replacement loads, rejects an unsafe archive path, and restores the previous pack. Session-state passed 165. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-BVrE5rGU.js` is 247.58 kB. Promoted: R126.07, R126.08, R127.06. Left `NOT_RUN`: R126.02, R126.05, R126.06, R126.09, R133.05. Agent A now has 903 `NOT_RUN`, 475 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. A physical microphone was not observed.

Product head `872b88a2636f20d6538020bab00ab17c4cdfa689` adds client acceptance checks for theme, large text, voice, privacy, palette, answers, speech storage, settings reset, Arabic copy, and en-XA navigation. Session-state passed 187. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-BVrE5rGU.js` is 247.58 kB. Promoted: AT-009, AT-010, AT-019, AT-026, AT-029, AT-032, AT-088, AT-110, AT-215, AT-216, AT-217, AT-218, AT-219, AT-224, AT-225, AT-304, AT-366, AT-369, AT-370, EXEC-115, EXEC-119, EXEC-190, EXEC-199, EXEC-204, EXEC-208. Left `NOT_RUN`: AT-033, AT-051, AT-365, EXEC-102, EXEC-203, R141.02. Agent A now has 878 `NOT_RUN`, 500 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified. The keyboard case remained and passed.

Pause for quota recovery saved a speech-pack and acceptance package on top of `57d98d9`. Focused follow-up cases passed 20. The already-started full session-state run finished with 207 passed and 0 failed. Security-client, lint, and the production build were not rerun. No row moved. Agent A remains at 878 `NOT_RUN`, 500 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. AT-033 stays `NOT_RUN` because playback returned `synthesis-failed`. Resume only when explicitly instructed.

Product head `ee56b749cd4f04bcba91771acd8ac78fa706e242` shows model availability and the last successful provider-check time. A live Check connection matched the engine time. Session-state passed 214. Security-client passed. R62.04 moved to `IMPLEMENTED_NOT_VERIFIED`. A1 retains 877 IDs: 352 `NOT_RUN`, 523 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is marked verified.

Product head `77035ac635bce0bde8ae976ab013fc3abde0e0b1` keeps a finished stream inside the conversation that started it, and a mode switch keeps a long draft and an inspected attachment. The first full session-state run on this head missed the loading and privacy cases. Those two cases then passed alone, and the immediate full rerun passed 208. Security-client passed 45. Lint exited 0 with 0 errors and 11 exhaustive-deps warnings. Production bundle `index-CKbYjJ2A.js` is 248.75 kB. Promoted: AT-027, AT-051, AT-141, AT-221, AT-231, AT-273, EXEC-099, EXEC-103, EXEC-104, EXEC-105, EXEC-106, EXEC-107, EXEC-116, EXEC-117, EXEC-198, EXEC-201, EXEC-202, EXEC-203, EXEC-206, EXEC-207, EXEC-209, EXEC-210. Left `NOT_RUN`: AT-031, AT-033, EXEC-100, EXEC-102, EXEC-200. Agent A lead rows now have 856 `NOT_RUN`, 522 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. A1 retains 877 IDs. The 503 released A2 rows remain `NOT_RUN`, and no A2 file was present to integrate. No row is marked verified. The A2 handoff hashes are unchanged.
