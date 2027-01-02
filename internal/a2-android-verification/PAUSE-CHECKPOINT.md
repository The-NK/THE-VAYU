# A2 Android verification nested run

Status: **NESTED EMULATOR RUN RECORDED**. Environment proof on this VM succeeded. The accelerated emulator booted, the debug APK was installed, and assigned Android rows were recorded. No row is verified.

Do not modify A1, A2, or B branches. Do not merge or deploy. Do not mark hardware-only requirements verified.

## Branch and revisions

| Item | Value |
| --- | --- |
| Verification branch | `cursor/vayu-a2-android-verification-ed5b` |
| Source branch | `cursor/vayu-d11-a2-balanced-6d7a` |
| A2 handoff SHA used | `5e47abef44add20c32a08077a42d4a1f361af2b3` |
| Verification HEAD at run start | `78a192b82264224092bfcf48ac4eea573dc026bd` |
| Android tree | `8f05ee59c09034958e8cfe6099b8f72c9142678e` |
| Nested build | `bld-20270102-c732fe96-d5f3-48e1-b68e-19c228f49ece` |

Earlier pause and resume proofs remain in `PAUSE-CHECKPOINT` history via git and in `RESUME-PROOF.md`. Those VMs had no `/dev/kvm`. This VM did.

## What remains blocked

- Physical phone: AT-289, AT-300, EXEC-154, EXEC-173, WQ-097, WQ-098, WQ-099, WQ-100
- Windows client: WQ-393 through WQ-400, EXEC-330, AT-326
- Clean CI dependency report: EXEC-169
- arm64 load: AT-299
- Sample-rate fixtures and USB unplug: AT-287, AT-288
- JNI: EXEC-140
- In-app overlay workflow: blocked by AND-SAFETY-OVERLAY-CLIP-001
- Unit tests: AND-UNITTEST-ANSWERFORMAT-001

See `RESULT-TABLE.md`, `acceptance-ledger.json`, `DEFECT-REPORT.md`, and `NESTED-PROOF.md`.
