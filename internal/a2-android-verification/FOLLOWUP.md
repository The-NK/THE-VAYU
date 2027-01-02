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
