# Defect report for A2 and Agent C

Date (UTC): 2027-01-02T13:20Z
Worker branch: `cursor/vayu-a2-android-verification-ed5b`
Source revision: `16b04068ebf7411330f88773a414c8fca6d6e32a`
Android tree: `8f05ee59c09034958e8cfe6099b8f72c9142678e`
Reference checkpoint: `47dbf6cb807a568fe5adb30cc665e6a064645690`

## ENV-ANDROID-KVM-001

Result: BLOCKED
Severity: verification blocker
Platform: Cloud Agent Linux VM, not a physical phone

Observed:
- Nested virtualization is not enabled on environment `4239feeb-06ae-11f2-88af-d6c969ff3bb3`.
- `/dev/kvm` is absent.
- `emulator -accel-check` exited 3 with `KVM requires a CPU that supports vmx or svm`.
- Accelerated boot of `vayu_api35` exited 1 with `x86_64 emulation currently requires hardware acceleration!`.
- `adb devices` listed no device.

Impact:
Assigned Android install, pairing, overlay, permissions, lifecycle, accessibility, Stop, and recovery tests were not executed. No emulator UI result and no physical-device result.

Not done:
- Software-only emulation was not used.
- No acceptance row was marked verified.
- Windows checks were not repeated.

Evidence:
- `internal/a2-android-verification/evidence/env-probe.txt`
- `internal/a2-android-verification/evidence/accel-check.txt`
- `internal/a2-android-verification/evidence/emulator-boot-retry.txt`
- `internal/a2-android-verification/evidence/adb-devices.txt`
- `internal/a2-android-verification/acceptance-ledger.json`

Resume requires nested virtualization and a completed environment build. This report does not certify the product.
