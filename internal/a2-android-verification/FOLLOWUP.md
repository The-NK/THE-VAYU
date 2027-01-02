# Follow-up emulator verification

Date (UTC): 2027-01-02
Base verification SHA: `93f0e0b5c4a3abb526339df2f62a6a3017e6cd6f`
A2 tip at follow-up: `19d1d5ae31f13baa5b440830c95d841b6e73abc7`
Android tree: `8f05ee59c09034958e8cfe6099b8f72c9142678e`
APK SHA-256: `7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8`

## Environment

The nested proof from the first run was preserved. This pass did not reinstall the SDK, re-download system images, or rewrite `setup-android-sdk.sh`.

- `/dev/kvm` remained `crw-rw-rw-` and read/write succeeded
- `emulator -accel-check` exited 0: KVM usable
- Existing AVD `vayu_api35` stayed booted with `-accel on`
- `sys.boot_completed=1`, release 15, ABI `x86_64`, `adb-ok`

Software emulation was not used.

## Scope

All 91 ledger rows were kept. Nested evidence `evidence/nested-20270102T1325Z/` was not deleted. New evidence is under `evidence/followup-20270102T1426Z/`.

No row is marked verified. Physical rows AT-289, AT-300, EXEC-154, EXEC-173, and WQ-097 through WQ-100 stay `UNRESOLVED_PHYSICAL`. Windows rows WQ-393 through WQ-400, EXEC-330, and AT-326 stay blocked or Windows scope. AT-288 stays blocked without a USB microphone.

## Result-label changes

- AT-299: `BLOCKED` -> `PARTIAL_EMULATOR`. An arm64-only fixture installed and launched under NDK translation. `libandroidx.graphics.path.so` was not mapped at launch. No physical arm64 device.
- WQ-435: `BLOCKED` -> `PARTIAL_EMULATOR`. Unsupported ABI install and truncated APK were classified; the previous package remained.
- WQ-437: `BLOCKED` -> `PARTIAL_EMULATOR`. Install session abandon and a killed `adb install` left the existing package present.

The 11 `FAIL_EMULATOR` rows stayed failed. Safety overlay controls, 130 percent clipping, and the missing listening notification were reconfirmed.

## Other follow-up observations

- Safety re-check: Display and orb controls stayed unreachable after scroll and search.
- Listening: Listening quietly and in-app Stop to Idle were recaptured. Shade still had no Vayu Stop notice.
- List events showed Thinking / Planning, then COMPLETED. EXECUTING Stop was not observed.
- meminfo: PSS 123501 kB before trim, 122250 kB after. No transcription pack.
- TalkBack: service bound and touch exploration on; swipe trail did not yield labeled accessibility focus.
- Device revoke: owner DELETE revoked android devices; the next command showed `Session expired. Pair again.`
- Protected surfaces: overlay hide on Permission manager required a stand-in VayuAccessibilityBridge enable. See `AND-OVERLAY-BRIDGE-001`.
- Corrected APK: none. A2 and A1 be14 android trees are unchanged.

## Regression tests

`python3 internal/a2-android-verification/tests/test_current_apk_defects.py`

Current APK: 4 tests, 4 failures.

- Safety overlay controls reachable
- 130 percent Sandbox Armed and Open calendar not clipped
- Listening notification includes Stop
- Mic-off banner appears once

## Counts after follow-up

91 recorded, 0 verified, 50 partial, 11 fail, 14 blocked, 8 unresolved physical, 7 observed, 1 Windows scope.

## AT-287 and AT-308 fixture pass

Base SHA for this pass: `e3d4371ccc85ded3330e1f2712e5134c588556d5`. Nested evidence and `evidence/followup-20270102T1426Z/` were kept. SDK setup was not repeated. `android/`, A1, and A2 were not edited. No row is marked verified.

Installed package after the arm64 fixture restore remained the A2 debug APK SHA-256 `7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8` with `primaryCpuAbi=x86_64`. Emulator `vayu_api35` stayed running with `-accel on`.

### AT-287

Reference fixtures were generated with espeak-ng for English, Hindi, and Telugu, then resampled to 16, 44.1 and 48 kHz. 440 Hz tones were also written at those rates. Recorded duration tolerance: 0.005 s.

English speech durations: 16 kHz 1.5648125 s, 44.1 kHz 1.5648073 s, 48 kHz 1.5648125 s. Peak-normalized resample to 16 kHz kept every speech fixture inside the tolerance. `/voice/validate` accepted short 16/44.1/48 kHz tones.

`/voice/transcribe` rejected the speech fixtures with HTTP 409 `speech_language_not_installed` because TinyASR packs were not installed and `speech_languages` was empty. The same `check_recording` function used by the engine accepted 16 kHz and rejected 44.1/48 kHz.

The Android app never exposes a microphone waveform. Listening UI showed `Listening quietly...` and an RMS-scaled orb. After timeout the UI returned Idle with no transcript. This is emulator plus engine stand-in evidence, not a physical microphone result. Older Windows evidence-manifest results were not copied.

AT-287: `BLOCKED` -> `PARTIAL_EMULATOR`.

### AT-308

Inventory on this VM and in the Android/backend tree:

- TinyASR code is present; `libtinyasr.so`, language packs, and `VAYU_SPEECH_DIR` are absent
- Android SpeechRecognizer is a live-mic path only; the app has no WAV fixture entry
- Desktop `vosk-browser` is declared; no model files were on this VM; Windows A2 UI checks were not repeated
- Whisper, faster-whisper, and Python Vosk were absent

English/Telugu/Hindi fixture IDs are listed in `evidence/followup-20270102T1426Z/cases/at287-at308/BENCHMARK.md`. Both available corpus paths were attempted. Quality, latency, and resource scores cannot be produced because a second runnable engine is absent.

AT-308 stays `BLOCKED`.

### New defect from this pass

`AND-MIC-BANNER-STALE-001`: after Safety Microphone & Voice was on, home still showed `Enable microphone access in Safety to dictate. You can still type a command.` while listening started and later returned Idle.

## Counts after AT-287 / AT-308 fixture pass

91 recorded, 0 verified, 51 partial, 11 fail, 13 blocked, 8 unresolved physical, 7 observed, 1 Windows scope.
