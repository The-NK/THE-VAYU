# Resume environment proof · 2027-01-02T13:23Z

This resumed worker VM did not receive nested virtualization. The saved environment setting and the successful nested build apply to newly started agents, not to this already-running VM.

## Saved setting versus this boot

- Environment `4239feeb-06ae-11f2-88af-d6c969ff3bb3` now stores `"virtualization": "nested"`.
- Nested build `bld-20270102-c732fe96-d5f3-48e1-b68e-19c228f49ece` succeeded at 2027-01-02T13:23:06Z.
- This VM booted at about 2027-01-02T13:13Z, before that build. Uptime at proof time was 10 minutes.
- Environment changes do not retrofit an already-running agent.

## Proof on this VM

Ubuntu 24.04.5 LTS. CPU flags contain `hypervisor` and do not contain `vmx` or `svm`. Kernel command line still includes `clearcpuid=vmx,svm`. `/dev/kvm` is absent. `[ -r /dev/kvm ] && [ -w /dev/kvm ]` failed.

Android SDK, emulator 37.3.10, adb 37.0.3, API 35 Google APIs x86_64 image, and AVD `vayu_api35` are present.

`emulator -accel-check` exited 3: `KVM requires a CPU that supports vmx or svm`.

Accelerated boot of `vayu_api35` exited 1: `x86_64 emulation currently requires hardware acceleration!`.

`adb devices` listed no device. `adb shell getprop sys.boot_completed` failed with `adb: no devices/emulators found`.

Software-only emulation was not attempted. No APK was installed on this resume. No acceptance row moved.

## Handoff revision now available

A2 branch `cursor/vayu-d11-a2-balanced-6d7a` advanced to `5e47abef44add20c32a08077a42d4a1f361af2b3`. `android/` is still tree `8f05ee59c09034958e8cfe6099b8f72c9142678e`. The Ubuntu handoff is `desktop/a2/ubuntu-android-handoff.md` on that branch. A snapshot is stored beside this proof. This worker did not modify the A2 branch.

## Next

A newly started agent on build `bld-20270102-c732fe96-d5f3-48e1-b68e-19c228f49ece` must repeat the environment proof on its own VM. Emulator tests start only after that VM shows `/dev/kvm` access, a successful `emulator -accel-check`, a completed Android boot, and working `adb` commands.
