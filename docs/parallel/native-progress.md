# Agent A · Native product

Private checkpoint on the isolated Agent A desktop-voice worktree. The central AX ledger and historical ledgers were not changed. Release stays **NOT READY**.

## Snapshot

- Branch: `cursor/native-a-desktop-voice-3c3f`
- Parent Agent A branch: `cursor/native-product-agent-a-3c3f`
- Common baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736` on `cursor/native-desktop-control-31a3`, targeting `vayu/private-voice` at `6ca196ed583eddee9a299c8ea0ffe3032bd6d433`
- Starting head: `4b458602cf602110efeb434aeb7ed0cbe46b52da`
- Tested product revision: `04665d1d615c916e45ae07e31195449aaf0e7632`
- Follow-up harness: `desktop/voice_gates.mjs` on this checkpoint commit. Product source was not changed in the follow-up.
- Documentation revision: this checkpoint commit, recorded after the product commit
- Runner: Windows Server 2022 VM, one interactive desktop, no `Win32_SoundDevice`, no audio PnP device, no second monitor, no NVDA, no TalkBack
- Toolchain observed this run: Node v22.24.0, Edge headless as the browser executable
- Installed app: not replaced. No installed Vayu executable was opened.
- Permission policy unchanged: routine allowed window positioning may proceed within an enabled policy; typing, clicking and closing still ask first
- Wake stays off. Hands-free remains a stored preference and still requires clicking voice to start.
- Untouched: Agent B branch, `docs/ax-current.csv`, historical ledgers, installed binary, merge, deploy, publish
- Live fixture windows were left alone. No VayuFixture, Notepad or live window-placement test was started from this worktree.

## Desktop slice · voice capture, denial, typed fallback and status

Client-only changes. No Agent B service contract was changed.

Baseline reproduction on `4b45860`, before the repair, in headless Edge with a stand-in engine and a fake `SpeechRecognition`:

- Mute, a missing microphone API, OS denial and a declined cloud-recording prompt each cleared the typed command. The notice was honest, but the draft was gone.
- Stopping a stand-in track set `readyState` to `ended` without firing `ended`. Listening stayed on screen until a later typed edit.
- Late cancelled transcripts, a replaced capture, disconnect isolation, typed edit during capture, pagehide and Stop during microphone check already held on that baseline.

Repair in `desktop/src/App.tsx` and `desktop/src/voice.ts`:

- Dictation no longer clears the command field before recognition produces text.
- Capture stops when a track is no longer live, including when `readyState` changes without an `ended` event.
- Track-end handling is ignored after Finish dictation, so Understanding can still wait for the engine transcript.

## Observed this run

These are build, browser stand-in and Chromium synthetic-track observations. They are not installed-app or physical-microphone evidence.

| Check | Result |
| --- | --- |
| `npm run build` | typecheck and Vite build passed on `04665d1` |
| `desktop/voice_gates.mjs` with headless Edge | 21 cases passed on this follow-up |
| Muted dictate | Notice `Microphone is muted in Voice settings.` Draft `keep this typed draft` stayed |
| Missing microphone API | Notice asked for the keyboard. Draft `typed because no mic api` stayed |
| OS denial | Notice `Microphone access denied. Check browser permissions.` Draft stayed. Later typed `Write note typed fallback` |
| Declined cloud prompt | No capture tracks. Draft `keep after decline` stayed |
| Ungranted `voice.microphone` | Notice asked to enable Microphone & Voice. Typing stayed available |
| Listening status | Heading Listening, live microphone canvas present. Stop cleared both |
| Track `stop()` | Capture left Listening and asked to type. Draft stayed editable |
| Late engine transcript after Stop | Field stayed `typed after engine cancel` |
| Disconnect during capture | Next sign-in command field was empty |
| `desktop/session_state.mjs` with Edge | 17 cases passed on the product revision |
| `desktop/voice_lifecycle.mjs` with Edge fake media stream | stop, pagehide, mute and unmount ended the synthetic track. This is not a physical microphone. |
| Physical microphone | BLOCKED. No `Win32_SoundDevice` and no audio PnP device. Speech capture was not observed. |
| Installed app | Not replaced and not opened |
| Wake | Left off |

## Follow-up · remaining stand-in desktop voice gates

Product source stayed at `04665d1`. This VM still lists no sound device. Wake stayed off. No held-out wake clip was run.

| Gate | Stand-in observation | Hardware remainder |
| --- | --- | --- |
| AX-14.4 push-to-talk after wake stays off | Hands-free stored. `getUserMedia` count stayed 0 until Dictate. Then Listening and one capture. Desktop has no wake listener. | Failed wake-threshold path was not run. AX-14.4 stays NOT_RUN. |
| Silence | A stand-in 440 Hz tone, then silence, ended Listening and kept draft `keep silence draft`. Tracks ended. | Physical speech silence was not observed. |
| No-speech recording limit | After about 28 seconds with no speech result, notice `Recording limit reached. Review the draft.` Draft stayed. | Same limit on installed hardware was not observed. |
| Mute while listening | Settings `Mute voice` ended live stand-in tracks. | Physical mute was not observed. |
| Permission loss | After `clearPermissions` and stand-in `track.stop()`, capture stopped and typing `typed after permission loss` stayed. | OS permission revoke without a synthetic track stop was not observed. |
| Device replacement | First Dictate requested `mic-a`. After selecting `mic-b`, the next Dictate requested `mic-b`. | Physical microphone switching was not observed. Opening Settings still stops capture. |
| Barge-in | Test playback set `speechSynthesis.speaking` true, then playback interrupted on this VM. Later Dictate reached Listening. | Spoken barge-in was not observed. No audio output device. |
| Worker crash | Engine `/voice/transcribe` returned 503 `recognizer crashed`. Notice matched. Draft stayed editable as `typed after crash`. Local Vosk worker was not loaded; `/english.tar.gz` is absent. | Installed recognizer crash was not observed. |
| Late transcription | After Finish then Stop, a held engine transcript `late first session` did not fill the later Listening session. Cancelled listen uploaded 0. | Physical late audio was not observed. |
| Uncertain text | Interim `uncertain partial` appeared and stayed editable as `uncertain partial edited`. | Physical partials were not observed. |

Cancelled-session isolation: a cancelled listen uploaded no audio. A cancelled Understanding session had already started one engine upload; the later session still ignored that transcript and stayed Listening.

## Checkpoint · AX-14.2 / AX-14.3 desktop voice denial and typed fallback

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-14.2 AX-14.3 lead A |
| Initial symptom and working control | Mute, missing API, denial and declined cloud recording cleared the typed draft. Late cancelled transcripts were already ignored. |
| Source and test locations | `desktop/src/App.tsx`, `desktop/src/voice.ts`, `desktop/voice_gates.mjs` |
| Affected interfaces and counterpart owner | Desktop client capture and draft. Agent B interpretation unchanged. |
| Steps and independent expected outcome | Start dictation with a typed draft, then mute, remove the microphone API, deny capture or decline cloud recording. The draft stays. Typing remains. No invented transcript. |
| Actual observation and effect counts | Headless Edge stand-in cases passed after the repair. Follow-up mute-while-listening and stand-in permission-loss cases also passed. No physical microphone capture was started. |
| Evidence class and redacted artifact reference | BROWSER stand-in. Not installed or microphone evidence. |
| Candidate revision and configuration | `04665d1d615c916e45ae07e31195449aaf0e7632`, Windows VM, no audio device |
| Finding, severity and affected scope | Draft loss on failed desktop dictation start. Installed binary was not retested. |
| Repair revision and independent retest | Repaired in `04665d1`. Agent C has not independently observed this checkpoint. |
| Unresolved dependency and next executable action | Observe mute, unplug and permission loss on an authorized installed candidate with a microphone. Do not enable wake. |
| Safe pause and rollback boundary | Revert `04665d1` on this branch. Installed app unchanged. |

## Reconciliation

Parallel ledger `docs/parallel/native-ledger.csv` still has 2,339 assignment rows. Rows not listed below remain `NOT_RUN` unless a previous Agent A checkpoint already changed them. No parallel row is `VERIFIED`.

- IMPLEMENTED_NOT_VERIFIED: AX-06.2, AX-08.2, AX-08.3, AX-09.1, AX-14.2, AX-14.3, BX-047, BX-048, BX-050, BX-066
- BLOCKED: BX-024, AX-27.1
- AX-14.1 remains NOT_RUN here. Wake stays off. No held-out clip run.
- AX-14.4 remains NOT_RUN. Stand-in push-to-talk started only after Dictate while wake stayed off. The failed wake-threshold path was not run.
- Central `docs/ax-current.csv` unchanged
- Installed, physical microphone, second-monitor, NVDA, TalkBack and pairing checks remain open
- Release recommendation: **NOT READY**

## Next independent action

Agent C can inspect `04665d1d615c916e45ae07e31195449aaf0e7632` and this checkpoint. Remaining desktop voice work needs an authorized installed candidate and a microphone. Do not replace the installed app from this branch. Do not enable wake.

## Interface proposal

No shared service contract change. Desktop dictation keeps the typed draft until recognition produces text. Agent B keeps speech and command schemas.
