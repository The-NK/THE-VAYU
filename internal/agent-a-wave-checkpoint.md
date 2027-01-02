# Agent A recovery checkpoint

Release stays **NOT READY**. This file reconstructs the missing recovery checkpoint from committed evidence. It does not change historical ledgers.

- Recovery branch: `cursor/native-product-agent-a-be14`
- Tested product revision: `449f26795fbfc7e8568e06ffdd370d2e7886a034`
- Parent: `cursor/native-product-agent-a-3c3f` at `4b458602cf602110efeb434aeb7ed0cbe46b52da`
- Shared baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736`
- Evidence detail: `docs/parallel/native-progress.md`

## What this recovery kept

Child product repairs for Windows Undo and Stop, Android pairing and voice recovery, accessibility, desktop voice, and pairing-link rejection were integrated. Origin allowlisting and overlay revocation were already on this branch before the session repair.

## What this recovery added

The installed Windows app can resume a DPAPI-protected session after restart. The pairing key is not saved. Disconnect clears the saved session.

## What is still open

Android device or emulator evidence, Docker, a second display, a microphone, screen readers, a real lock screen, installed Stop certification, and Agent B research cancel during a provider wait.

The module continuation integrated Android overlay and session repairs, desktop stale-session checks, voice language and client cancel repairs, history isolation, Windows lock and session recovery, and the 320px orb clamp. Independent reruns after those integrations: diamond passed on the rebuilt client, the saved top-left orb no longer covered Assistant at 320px, voice gates passed 42, session-state passed 17 on rerun, Android unit tests stayed 80 with 1 skip, and the third full live suite passed 38 with `live_9` p95 63 ms after earlier full-suite misses at 106 ms and 101 ms. The gate was not weakened.

Later integrated repairs: presentation-mode private preview masking, research URL and re-synthesize abort, Android task-list retry with one follow per task, late logout and mixed-account isolation, and orb snap persistence. Coordinator reruns after that integration: cargo 32 passed and 38 ignored, security-native 5 passed, session-state 17 passed on rerun after a first-case 5 second navigation timeout, voice gates 47 passed, Android unit tests 84 with 1 skip, diamond passed, and snap persistence passed after a disposable engine restart cleared `session_limit`.

The next module pass integrated native settings temp recovery, orb keyboard placement and drag cancel, signed-out research fail-closed requests, serialized session-store writes, Android Safety-read and follow-revocation repair, Hinglish settings pack mapping, and collapsed native-orb Stop. Coordinator reruns after that integration: cargo 38 passed and 38 ignored, voice gates 50 passed, security-client 13 passed, security-native 5 passed, session-state 18 passed on rerun after a first-case 5 second navigation timeout, Android unit tests 87 with 1 skip, and the Hinglish settings check passed on the allowed 1420 client.

A successful settings load now also drops a leftover `native.tmp`. Coordinator cargo after that integration: 39 passed, 0 failed, 38 ignored.

Later integrated repairs: Android failed routines and memory reads keep the previous lists; a foreign task list is ignored; Settings catalog strings follow the display locale; a keyboard orb place survives restore. Coordinator reruns: Android 88 tests with 1 skip, security-client 14 passed, security-native 5 passed, session-state 18 passed on rerun, diamond passed on the matching 1420 client, voice gates 50 passed, cargo 42 passed and 38 ignored.

An expanded orb panel now restores from its collapsed anchor after lock hide. Coordinator cargo: 44 passed, 0 failed, 38 ignored. Product disconnect research abort was recorded from source inspection.

Later: Android audit and security failed reads keep shown state, empty history stays bound to the signed-in account, native orb Stop cancels listening, and the Inspector dump hides with private previews. Android unit tests: 90 with 1 skip. Integrated security-client: 16 passed. Integrated session-state did not record a full pass: two runs failed only the first case on the 5 second navigation timeout, and the other 20 cases passed. Voice Speaking-phase work is unfinished and uncommitted. The user asked to pause. Resume from `internal/agent-a-pause-checkpoint.md`. Release stays **NOT READY**.

After resume: integrated session-state passed 21 on rerun after one first-case 5 second navigation timeout. Integrated security-native passed 5. Playback now enters Speaking even when Edge does not fire `onstart`, and Stop ends that playback. Integrated voice gates passed 51. The timeout was not raised. Wake stayed off. Remaining display copy is still only partly localized. Release stays **NOT READY**.

Full-scope continuation from `0d4115d`: the parallel ledger still has 1370 Agent A `NOT_RUN` rows, 8 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. Those labels were not changed. Agent B `4327e26` stores a running research record before provider work, but the query response still returns the id only at completion. The durable backlog is `internal/agent-a-module-backlog.md`.

Later integrated work: S4 memory, audit, reminder, and capability coverage; W3 session-load and shortcut inspection with no native change; U3 remaining settings and palette labels; A3 unverified command stub dropped after a successful retry; V2 speech labels and voice announcements follow the display locale. Coordinator reruns: security-client 22, security-native 5, cargo 44 passed and 38 ignored, Android 104 with 1 skip, session-state 22 after V2, voice gates 52, diamond passed on the rebuilt 8080 client. The 5000 ms timeout was not raised. `live_9` stays 100 ms. Wake stayed off.

Later: S5 remaining read coverage, U4 settings and accessibility labels, A4 unreadable cancel and related replies, V3 unnamed device labels, and W4 failed native save rollback including the keyboard-place flag. Coordinator reruns: security-client 25, cargo 48 passed and 38 ignored, Android 119 with 1 skip, session-state 22 after two first-case 5000 ms timeouts, voice gates 53, diamond passed on the rebuilt 8080 client. The timeout was not raised. `live_9` stays 100 ms. Wake stayed off. Release stays **NOT READY**.

Later: S6 remaining mutation coverage, W5 settle and restore inspection with no native change, U5 remaining settings control labels, A5 unreadable command and task replies, and V4 research labels and stop notices. Coordinator reruns: security-client 27, cargo 48 passed and 38 ignored on the Windows tree, Android 129 with 1 skip, session-state 22 after one first-case 5000 ms timeout and again after V4, voice gates 54, diamond passed on the rebuilt 8080 client. The timeout was not raised. `live_9` stays 100 ms. Wake stayed off. Release stays **NOT READY**.

Later: U6 floating and privacy setting labels, A6 unreadable memory and security-status bodies, V5 remaining research error notices, W6 failed overlay visibility and always-on-top saves, and S7 remaining mutation coverage. The first independent V5 voice-gate run failed because the new case read the research-mode alert before the revision notice arrived. The gate was repaired to wait for that notice. Coordinator reruns: security-client 32, cargo 49 passed and 38 ignored, Android 133 with 1 skip, session-state 22 after one first-case 5000 ms timeout, voice gates 55, diamond passed on the rebuilt 8080 client. The timeout was not raised. `live_9` stays 100 ms. Wake stayed off. Release stays **NOT READY**.

Later: S8 task, pairing, model, and owner-impact coverage; W7 failed settle and restore place saves; U7 remaining settings headings and actions; V6 research helper errors; A7 blank pairing token. Coordinator reruns: security-client 34, cargo 50 passed and 38 ignored, Android 139 with 1 skip, session-state 22 after one first-case 5000 ms timeout, voice gates 56, diamond passed on the rebuilt 8080 client. The timeout was not raised. `live_9` stays 100 ms. Wake stayed off. Agent B head is now `3c22522`. The research query still returns the id only when the request finishes. Release stays **NOT READY**.

Later: W8 failed keyboard-nudge window restore; S9 research, transcribe, version, session, and logout coverage; V7 empty research engine-error fallback; A8 pairing-token whitespace and length; W9 failed reset restore; S10 owner add, rotate, reauth, and stream coverage; U8 remaining settings help and pairing labels. The first integrated V7 voice-gate run failed on an earlier re-synthesize wait, and the immediate rerun passed 57. Coordinator reruns: security-client 40, cargo 52 passed and 38 ignored, Android 145 with 1 skip, session-state 22 after one first-case 5000 ms timeout, voice gates 57, diamond passed on the rebuilt 8080 client. The timeout was not raised. `live_9` stays 100 ms. Wake stayed off. Agent B head is now `e1517e1`. The research query still returns the id only when the request finishes. Release stays **NOT READY**.

Later: U9 remaining palette and field labels; A9 rejected stored-token conversation id; V8 voice-notice inspection with no product change; W10 failed expand window restore; S11 rejected pairing key before sign-out. Coordinator reruns: security-client 43, security-native 5, cargo 53 passed and 38 ignored, Android 148 with 1 skip, session-state 22 after one first-case 5000 ms timeout, voice gates 57, diamond passed on the rebuilt 8080 client. The timeout was not raised. `live_9` stays 100 ms. Wake stayed off. Agent B head remains `e1517e1`. The research query still returns the id only when the request finishes. Release stays **NOT READY**.

Later: U10 remaining header and palette mode labels; A10 surrounding-whitespace session tokens; V9 research-panel inspection with no product change; W11 failed orb show or hide; S12 rejected returned pairing token. Coordinator reruns: security-client 44, security-native 5, cargo 54 passed and 38 ignored, Android 154 with 1 skip, session-state 22 after one first-case 5000 ms timeout, voice gates 57, diamond passed on the rebuilt 8080 client. The timeout was not raised. `live_9` stays 100 ms. Wake stayed off. Agent B head is now `d2507e2`. The research query still returns the id only when the request finishes. Release stays **NOT READY**.

Pause for transfer. Product head before the pause commit: `81d18b74b6544d3483adae35c872c85427fe577e`. Integrated this wave: S13 security-client 45, W12 cargo 55 passed and 38 ignored, U11 session-state 22 after one first-case timeout, A11 Android 159 with 1 skip, V10 voice gates 57 on the voice tree. Integrated voice gates and diamond were not rerun after U11. Resume from `internal/agent-a-pause-checkpoint.md`. Release stays **NOT READY**.
