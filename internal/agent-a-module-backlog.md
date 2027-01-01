# Agent A module backlog

Base: `0d4115d51b8c6ddfb092f4f061d6ae1c899c0833`. PR #10. Release stays **NOT READY**. Central AX ledger, historical ledgers, and `docs/parallel/native-ledger.csv` stay unchanged. No row is marked verified by this backlog.

## Ledger reconciliation

`docs/parallel/native-ledger.csv` has 2339 rows. Agent A is lead on 1380 of them: 1370 `NOT_RUN`, 8 `IMPLEMENTED_NOT_VERIFIED`, 2 `BLOCKED`. Agent B is lead on 959 `NOT_RUN` rows. Those counts are a reconciliation snapshot, not a verification result.

Agent A lead rows still waiting on evidence or a blocker:

| ID | Status | Next concrete step | Evidence destination |
| --- | --- | --- | --- |
| BX-047 | IMPLEMENTED_NOT_VERIFIED | Lock and protected OS boundary remain blocked on this VM. Do not trigger a real lock screen. | `docs/parallel/native-progress.md` |
| BX-048 | IMPLEMENTED_NOT_VERIFIED | Repeat on the installed candidate only when an install is authorized. Do not replace the installed app. | `docs/parallel/native-progress.md` |
| BX-050 | IMPLEMENTED_NOT_VERIFIED | Installed same-title focus case remains open until an authorized install. | `docs/parallel/native-progress.md` |
| BX-066 | IMPLEMENTED_NOT_VERIFIED | Installed Undo and monitor cases remain open. Second display is unavailable. | `docs/parallel/native-progress.md` |
| AX-06.2 | IMPLEMENTED_NOT_VERIFIED | Installed two-Notes reproduction remains open. | `docs/parallel/native-progress.md` |
| AX-08.2 | IMPLEMENTED_NOT_VERIFIED | Remaining acknowledgement-loss cuts need the installed candidate. | `docs/parallel/native-progress.md` |
| AX-08.3 | IMPLEMENTED_NOT_VERIFIED | Agent C observes installed J04. Do not replace the installed app. | Agent C |
| AX-09.1 | IMPLEMENTED_NOT_VERIFIED | Repeat Stop timing on the installed candidate. Keep `live_9` at 100 ms. | `docs/parallel/native-progress.md` |
| BX-024 | BLOCKED | Microphone and installed lifecycle observation are unavailable. Do not re-probe. | `docs/parallel/native-progress.md` |
| AX-27.1 | BLOCKED | Android runtime is unavailable. Do not install the APK. | `docs/parallel/native-progress.md` |

The 1370 Agent A `NOT_RUN` rows stay `NOT_RUN`. Hardware-independent product work continues against `docs/contract.txt` without rewriting those rows.

## Already preserved

- Origin allowlist includes `https://tauri.localhost`
- Overlay revocation stops the Android overlay service in code
- Desktop session resume stores a DPAPI token and does not save the pairing key
- PC control starts disabled after process start
- Wake stays off
- Playback enters Speaking when speech starts, and Stop ends that playback
- Command-surface idle prompt, voice phases, and Stop, Pause, and Resume follow the display catalog

## Executable packages

Each package names the product change, the test criterion, and the evidence destination. A worker inspects first and changes code only for a genuine defect.

| ID | Module | Product change | Test criterion | Evidence destination |
| --- | --- | --- | --- | --- |
| W1 | Windows runtime | Fix a hardware-independent defect in session resume, leftover writes, shortcut registration failure, tray recovery, crash recovery, or saved overlay visibility. If inspection finds none, record that and make no native change. | `cargo test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop`. Run the live suite only if typing, click, Undo, or Stop behavior changes. Keep `live_9` at 100 ms. | `internal/windows-module-checkpoint.md` |
| A1 | Android lifecycle | Fix a hardware-independent defect in pairing, reconnect, permission revocation state, secure storage, configuration recovery, failed reads, or notification privacy. Keep the AT-306 finding unless source shows capture can survive a hidden main window. | `android\gradlew.bat testDebugUnitTest --offline --rerun-tasks`. Preserve 90 tests, 0 failures, 1 skip unless new coverage replaces that count. Do not install the APK. | `internal/android-module-checkpoint.md` |
| V1 | Voice control | Fix a hardware-independent defect in capture cancel, playback Stop, stale callbacks, or English, Hindi, Telugu, and Hinglish draft handling. Do not enable wake. Do not claim server-side research cancel. | `node desktop/voice_gates.mjs` with Edge. Wake stays off. | `internal/voice-module-checkpoint.md` |
| U1 | UI and accessibility | Move remaining settings headings and primary navigation labels into the display catalog. English labels used by current tests stay the same. Fix a keyboard, contrast, motion, scale, or narrow-layout defect if inspection finds one. | `npm run typecheck` and `desktop/session_state.mjs` with Edge. Do not raise the 5000 ms timeout. Diamond runs after the coordinator rebuilds the 8080 client. | `internal/ui-module-checkpoint.md` |
| S1 | Security and permissions | Fix a hardware-independent defect in stale session replies, account isolation, permission revocation, or secret redaction. Do not weaken the permission policy: routine positioning may proceed; typing, clicking, and closing still ask first. | `npm run typecheck` and `node desktop/security_client.mjs`. Run `desktop/security_native.mjs` only when port 5173 is free. | `internal/security-module-checkpoint.md` |

## Joint dependency

Agent B head is now `bd25b64bdef46f975f0f2206573e8707e6164917`. On that head, a live query stores a `running` record before provider work, and `cancel()` still requires that stored record. The provider loop checks the cancel flag. `/research/query` still returns the research id only when the request finishes, and the desktop client has no in-flight id to cancel. This branch's own engine still stores the record when the query returns. Agent A does not edit Agent B. Client abort and late-result ignore stay in place until B exposes the in-flight id.

The local engine on this branch was not re-tested for that B change. Do not treat the B source read as a live cancel observation.

## External blockers

Recorded once. Do not re-probe on this VM.

- Android device or emulator, firmware virtualization false
- Microphone, second display, NVDA, TalkBack, real lock screen, real presentation mode
- Docker and self-hosted workers were absent on the earlier probe
- `VAYU_TESTER_KEY` is unset, so `pairing_lifecycle.mjs` stays unrun
- Installed Windows app is not replaced from this branch

## Resume

Continue from `0d4115d` on `cursor/native-product-agent-a-be14`. Dispatch W1, A1, V1, U1, and S1. Integrate a worker commit only after an independent rerun. Then select the next executable package. Release stays **NOT READY**.

## Package status

- W1: inspection on `7a67943` found no new hardware-independent native defect. Coordinator rerun of `cargo test --bin vayu-desktop`: 44 passed, 0 failed, 38 ignored. Checkpoint integrated. Live suite not rerun. `live_9` stays 100 ms.
- A1, V1, U1, and S1 are in progress on their worktrees. Do not integrate them until an independent rerun.
- Next after those packages: remaining settings field copy, then any genuine defect those inspections leave open. Hardware blockers stay recorded and are not re-probed.
