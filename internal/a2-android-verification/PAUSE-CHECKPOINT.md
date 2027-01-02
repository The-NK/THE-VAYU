# A2 Android verification pause checkpoint

Status: **PAUSED**. Nested virtualization is not enabled. Resume only after nested virtualization is enabled and the environment build completes.

Do not attempt software-only Android emulation. Do not repeat the failed virtualization probes recorded here. Do not modify A1, A2, or B branches. Do not merge or deploy. Do not mark any acceptance row verified.

## Branch and revisions

| Item | Value |
| --- | --- |
| Verification branch | `cursor/vayu-a2-android-verification-ed5b` |
| Source branch | `cursor/vayu-d11-a2-balanced-6d7a` |
| Parent handoff | PR #11 |
| Source HEAD at branch creation | `16b04068ebf7411330f88773a414c8fca6d6e32a` |
| Reference checkpoint | `47dbf6cb807a568fe5adb30cc665e6a064645690` |
| A2 freeze | `0a38194b309ce4bf25ed56f724b4110e284b2e5d` |
| Android product commit | `6b03321a041f64dbdff8e674fdc54d8d54505b74` |
| Android tree | `8f05ee59c09034958e8cfe6099b8f72c9142678e` |

`android/` is identical at freeze `0a38194`, checkpoint `47dbf6c`, and A2 HEAD `16b0406`. This worker did not edit `android/`, `desktop/a2/`, A1, A2, or B.

A2 source branch `cursor/vayu-d11-a2-balanced-6d7a` remained at `16b04068ebf7411330f88773a414c8fca6d6e32a`.

## Assignment preserved

Execute A2 Android install, pairing, overlay, permissions, lifecycle, accessibility, Stop, and recovery tests against the product revision above. Record each acceptance ID, actual result, source revision, and evidence. Distinguish emulator evidence from physical-device evidence. Do not duplicate Windows checks.

A2 left 87 Android rows blocked because the handset, emulator image, and SDK were absent. Those IDs are listed in `acceptance-ledger.json`. `AT-326` is a Windows NVDA walkthrough and stays out of this Android run.

No assigned device row was executed. No row is PASS, FAIL, or VERIFIED.

## Environment evidence already collected

Collected on 2027-01-02 before this pause. These probes are not to be repeated on the current VM.

- Environment `4239feeb-06ae-11f2-88af-d6c969ff3bb3` has `environment.json` platform ubuntu, `virtualization` unset, and no active build.
- CPU flags contained `hypervisor` and did not contain `vmx` or `svm`.
- Kernel command line included `clearcpuid=vmx,svm`.
- `/dev/kvm` was absent. `[ -r /dev/kvm ] && [ -w /dev/kvm ]` failed.
- `dmesg` recorded `kvm_intel: VMX not supported by CPU`.
- Android SDK was absent at the start of this worker.
- After the free SDK install, `emulator -accel-check` printed `KVM requires a CPU that supports vmx or svm` and exited 3.
- Accelerated boot of AVD `vayu_api35` (`system-images;android-35;google_apis;x86_64`, Pixel 6) failed with `x86_64 emulation currently requires hardware acceleration!` and emulator exit 1.
- `adb devices` listed no device.
- Software-only emulation was not attempted.
- No physical Android device was attached. Physical-device evidence: none.
- Firebase Test Lab and gcloud were not logged in. No Test Lab run.

Raw logs: `evidence/`.

## Setup saved on this VM

These installs completed before the pause. An environment rebuild may discard them. Reinstall with `scripts/setup-android-sdk.sh` after the new build if they are gone.

- Command-line tools `commandlinetools-linux-17093898_latest.zip`
  - SHA-1 `004febf4fc1c08a429c3a8bb9811ce5b48c69652`
  - SHA-256 `c71a5ad028f8cd0ed744b0876beb0007f93d082a7ba3e215685bb2b6420da9d3`
- SDK root `$HOME/Android/Sdk`
- Packages: platform-tools 37.0.3, emulator 37.3.10 (build 16970787), platforms;android-35, build-tools;35.0.0, system image android-35 google_apis x86_64 r09
- AVD: `vayu_api35`
- Java: OpenJDK 21.0.13

## Local assemble already finished

`:app:assembleDebug` completed before the pause. This is a package observation, not an install or device result.

- APK: `android/app/build/outputs/apk/debug/app-debug.apk` (not committed)
- Bytes: 17822953
- SHA-256 on this VM: `ad0493cbd4498de147d17df84486dcf280759b93e789b969d69ac1a3f5ece203`
- Package: `com.vayu.agent` versionName `0.4.0` versionCode 4
- minSdk 26, targetSdk 35
- native-code: arm64-v8a, armeabi-v7a, x86, x86_64
- A2 previously recorded a different local debug hash for the same byte size: `d66ee6c4a71115cf9054ad40a09bd9d8fa9dfc7f0104b9dc7cb41ca039ae965c`. Debug APK hashes can differ across hosts. Neither hash is install evidence.

Unit tests were not started. The APK was not installed.

## Resume

1. Wait until nested virtualization is enabled and the environment build completes.
2. On the rebuilt VM, confirm `/dev/kvm` and `emulator -accel-check` once. If either fails, stop and report. Do not use software emulation.
3. Reinstall the SDK with `scripts/setup-android-sdk.sh` if the rebuild removed it.
4. Boot the accelerated emulator and confirm adb connectivity.
5. Continue the preserved A2 Android assignment against Android tree `8f05ee59c09034958e8cfe6099b8f72c9142678e`.
6. Keep emulator evidence separate from physical-device evidence.

## Reports for A2 and Agent C

- Defect: accelerated Android emulator cannot boot on this VM because nested virtualization is off. Evidence: `evidence/accel-check.txt`, `evidence/emulator-boot-retry.txt`, `evidence/adb-devices.txt`.
- All assigned Android device rows remain BLOCKED. See `acceptance-ledger.json`.
- No physical-device certification.
- No Windows retest.
