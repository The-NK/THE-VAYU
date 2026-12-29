# Vayu checkpoint log

## Baseline f6cab48
Reviewed FastAPI, policy, sandbox, JSON memory, audit, React/Vite, Tauri preflight and Android HTTP client. All private routes shared a single unauthenticated runtime. App and message adapters recorded simulated outcomes. Transcript bytes were text. Raw pattern counts and audit fields could retain private content. The client fetched six collections per command. Deployment used fixed ports. No production release or external provider authorized.

## Private engine
22 tests and Ruff passed. Render schema validation passed. Added single-owner pairing, scoped grants, bounded command replay, full memory encryption, minimized audit fields, unique note paths, correction and multi-step handling. External delivery remains unavailable. First Docker build failed at the workspace TLS issuer. Retesting with a temporary BuildKit trust bundle.

## Stream and browser
24 engine tests passed including streamed results, confirmation replay and permission checks on undo. Chromium exercised a real local API, offline recovery, blocked actions, temporary reminders and permission grants. Axe found no issues on the two conversation views. Inspected both captures and shortened the mobile placeholder. Optional Vosk runs in a lazy worker. Audio fixture verification follows separately. pip 26.3.1 resolved the environment audit findings.

## Android and permission regressions
28 backend tests pass, including eight concurrent requests sharing one key, default denial, origin checks, revocation, undo, memory wipe and rate limits. Kotlin 2.0.21 compiled LocalSafetyGuard and JUnit passed all three guard tests. The Android app now requires HTTPS pairing, requests audio on tap, uses on-device recognition, edits transcripts before submission and removes fabricated fallback data. Calendar launching is a local confirmation only. Android SDK, emulator and hardware verification remain open.

## Voice and container checks
Both production images built using a temporary CA mount. The engine passed its Docker health check on PORT 9372. Nginx initially could not read a mode-0600 configuration, then the loopback probe inherited a proxy. Fixed the config mode and static ownership and disabled proxy use for the probe. The read-only web container passed Docker health. The real Chromium permission-denial, cancellation, approval, reversal, filtering and logout checks passed. Both Rust preflight tests passed.

The recorded five-word Vosk phrase passed after allowing longer local finalization. Warm recognition reused the loaded model and Escape ended a second capture. General dictation misheard both synthetic calendar commands. The test edited one transcript before submission and verified a completed calendar query. Added a separate restricted grammar for common English commands. Full software and device acceptance remains open.

## Voice verification
Quick commands correctly transcribed both synthetic calendar queries, submitted each after review and produced completed results. The first click through result took 14.21 s and 12.43 s respectively. Subsequent mic startup took 250 ms and 164 ms. Details and outstanding gates are in docs/verification.md. See docs/deployment.md for isolation and setup.

## Continue from this branch
Use `vayu/private-voice`. The last implementation and documentation checkpoint is `cfd008a`. Start with README.md and docs/verification.md. For offline English dictation, run `sh prepare-speech.sh` in desktop before building. The model is excluded from Git.

The floating voice orb is a design concept only. The proposed overlay sits above other apps, can be dragged and collapsed, and opens a microphone panel with a live waveform, Finish and Cancel. The current web client has in-page controls. No system-wide overlay or wake word is implemented.

Keep SRIT untouched. Do not deploy publicly, purchase services or enable sensitive integrations without approval.
