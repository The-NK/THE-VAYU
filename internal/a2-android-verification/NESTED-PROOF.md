# Nested-virtualization Android proof · 2027-01-02

This VM booted from nested build `bld-20270102-c732fe96-d5f3-48e1-b68e-19c228f49ece`. Proof succeeded. The debug APK was installed only after boot and adb succeeded.

## Revisions

| Item | Value |
| --- | --- |
| Verification branch | `cursor/vayu-a2-android-verification-ed5b` |
| Verification HEAD at run start | `78a192b82264224092bfcf48ac4eea573dc026bd` |
| A2 handoff SHA | `5e47abef44add20c32a08077a42d4a1f361af2b3` |
| Android tree | `8f05ee59c09034958e8cfe6099b8f72c9142678e` |
| Android product commit | `6b03321a041f64dbdff8e674fdc54d8d54505b74` |
| Debug APK SHA-256 | `7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8` |

A2 origin later advanced past the assigned handoff SHA. This run used `5e47abef44add20c32a08077a42d4a1f361af2b3`. A2, A1, B, and `main` were not edited.

## Environment proof

Recorded in `evidence/nested-20270102T1325Z/env-proof.txt`.

- Ubuntu 24.04.5 LTS
- `uname -a`: `Linux cursor 6.12.120+ #1 SMP PREEMPT_DYNAMIC Thu Dec 31 16:04:33 UTC 2026 x86_64`
- CPU flags include `vmx` and `hypervisor`; `svm` count 0
- `lscpu`: Virtualization VT-x, Hypervisor vendor KVM, type full
- `/proc/cmdline` does not include `clearcpuid=vmx,svm`
- `ls -l /dev/kvm`: `crw-rw-rw- 1 root 103`
- `[ -r /dev/kvm ] && [ -w /dev/kvm ]` succeeded; Python `os.open(..., O_RDWR)` succeeded
- SDK installed with `internal/a2-android-verification/scripts/setup-android-sdk.sh`
- Emulator 37.3.10, adb 37.0.3, system image `system-images/android-35/google_apis/x86_64`, AVD `vayu_api35`
- `emulator -accel-check` exit 0: `KVM (version 12) is installed and usable.`
- Boot command: `emulator -avd vayu_api35 -accel on -no-snapshot -no-boot-anim` with a visible window on `DISPLAY=:1`
- `sys.boot_completed=1`, `ro.build.version.release=15`, `ro.product.cpu.abi=x86_64`, `adb shell echo adb-ok` returned `adb-ok`

Software-only emulation and `-accel off` were not used.

## Build and install

From `android/`: `./gradlew assembleDebug testDebugUnitTest --no-daemon`

- `assembleDebug` succeeded
- `:app:compileDebugUnitTestKotlin` failed: `AnswerFormatTest.kt:33:15 Unresolved reference 'E'.`
- `AnswerFormatTest.kt` was not patched
- `adb install -r` printed `Success`
- Package `com.vayu.agent` versionName `0.4.0` versionCode `4`
- First launch showed the unpaired pairing dialog and no OS permission prompt
- Pairing used a freshly generated local engine key. Secrets were not printed.
- Stand-in overlay evidence is the unexported `VayuFloatingOrbService`, a `147x147` `APPLICATION_OVERLAY` window, and the Hide/Stop notification. Launcher screenshots did not clearly show a distinct orb.

## Evidence root

`internal/a2-android-verification/evidence/nested-20270102T1325Z/`

No acceptance row is marked verified. Emulator and stand-in results are labeled in the ledger. Physical-phone rows remain unresolved.
