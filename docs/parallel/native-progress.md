# Agent A · Native product

Private checkpoint on the isolated Agent A Android worktree. The central AX ledger and historical ledgers were not changed. Release stays **NOT READY**.

## Snapshot

- Branch: `cursor/native-a-android-3c3f`
- Parent Agent A branch: `cursor/native-product-agent-a-3c3f`
- Common baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736` on `cursor/native-desktop-control-31a3`, targeting `vayu/private-voice` at `6ca196ed583eddee9a299c8ea0ffe3032bd6d433`
- Starting head: `4b458602cf602110efeb434aeb7ed0cbe46b52da`
- Tested product revision: `5df1f8b5d61d9d258ba1aef3f95b8270cb0b866e`
- Documentation revision: this checkpoint commit, recorded after the product commit
- Runner: Windows Server 2022 VM, one interactive desktop, no microphone, no Android device, no emulator binary, no AVD, no system image. `Win32_Processor.VirtualizationFirmwareEnabled` was False.
- Toolchain observed this run: OpenJDK 21.0.13, Android SDK at `C:\Users\Docker\AppData\Local\Android\Sdk`, adb from platform-tools
- Installed app: not replaced. APK was not installed.
- Wake stays off. Earlier wake measurements remain below the 90% / 5% bar. Wake was not enabled.
- Untouched: Agent B branch, backend policy, `docs/ax-current.csv`, historical ledgers, installed binary, merge, deploy, publish

## Android slice · voice, permission denial, pairing client, recovery

Client-only changes. No Agent B service contract was changed. The existing engine still returns 409 for a used challenge, 410 for an expired challenge and 403 for the wrong account. The Android client now maps those codes.

Repair:

- `VoiceDraftSession` applies a transcript only for the live capture generation. A cancelled or replaced capture cannot fill a later typed draft. A typed edit during capture stays in the field.
- Denied Safety microphone, denied OS microphone and lost capture keep typing available and invent no transcript.
- Denied overlay keeps the in-app typed route. Overlay remains off until separately allowed.
- Pairing UI still requires an explicit accept. Consumed, expired and wrong-account codes stay unpaired and ask for a new code.
- A lost command or confirmation reply is marked Interrupted/uncertain. The typed command is restored. The client does not resend it. A local `offline_` card is not asked of the PC.
- A 401 during a command signs the phone out, restores the draft and asks to pair again.
- A late executing poll cannot replace a completed task.

## Observed this run

These are unit, package and environment observations. They are not emulator or handset evidence.

| Check | Result |
| --- | --- |
| Android `testDebugUnitTest` | 38 tests, 0 failures, 1 ignored (`EnginePairingTest.liveEngine`) |
| Late cancelled transcript | Unit tests kept a later typed draft and applied only the live generation |
| Permission denial | Unit tests kept typing, invented no transcript, and left overlay off |
| Pairing client | Unit tests mapped 409, 410 and 403. Invalid public pairing links still change nothing. TLS fixtures from the previous pairing suite still passed. |
| Lost reply recovery | Mock engine disconnect kept the draft, marked the card uncertain and sent `/commands` once |
| Revoked session | Mock 401 signed out, restored the draft and asked to pair again |
| Debug APK | SHA-256 `A0357F8B22EA18BCDD60BEF475B66696BC71329F628ADED9B287FC6B64EB41DF`, 17741033 bytes, Android Debug signer |
| `adb devices` | Listed no device. APK was not installed. |
| Emulator | BLOCKED. `emulator.exe` is absent, no AVD directory, no system image, firmware virtualization disabled. Emulator was not started. |
| Microphone | Rechecked. No `Win32_SoundDevice` and no audio PnP device. Capture was not observed. |
| Device UI | Not observed |
| Wake | Left off |

## Checkpoint · AX-14 / voice late callback and denial

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-14.2 AX-14.3 lead A; J10 |
| Initial symptom and working control | A cancelled recognizer callback could still be applied to a later draft. OS microphone denial produced no banner. |
| Source and test locations | `VoiceDraftSession.kt`, `ClientPermissionPolicy.kt`, `CommandViewModel.kt`, `VoiceDraftSessionTest`, `ClientPermissionPolicyTest`, `CommandClientRecoveryTest` |
| Affected interfaces and counterpart owner | Android client capture and draft. Agent B interpretation unchanged. |
| Steps and independent expected outcome | Cancel capture, type a new draft, deliver the old transcript. Deny microphone. The later draft stays. No invented transcript. Typing remains. |
| Actual observation and effect counts | Unit tests passed. No microphone capture was started. |
| Evidence class and redacted artifact reference | UNIT. Not device or microphone evidence. |
| Candidate revision and configuration | `5df1f8b5d61d9d258ba1aef3f95b8270cb0b866e`, Windows VM, no audio device |
| Finding, severity and affected scope | Client isolation and denial copy are in the candidate. Device mute, unplug and TalkBack remain open. |
| Repair revision and independent retest | Repaired in `5df1f8b`. Agent C has not independently observed this checkpoint. |
| Unresolved dependency and next executable action | Observe capture, mute and permission loss on an authorized Android runtime with a microphone. Do not enable wake. |
| Safe pause and rollback boundary | Revert `5df1f8b` on this branch. Installed app unchanged. |

## Checkpoint · AX-15 / AX-27 pairing and Android client

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-15.1 AX-15.3 AX-27.1 AX-27.3 lead A; BX-086 BX-087; J12 J13 |
| Initial symptom and working control | Consumed and expired pairing codes used the generic rejection banner. Overlay denial copy existed only in Safety. |
| Source and test locations | `VayuRepository.kt`, `PairingScreen.kt`, `EnginePairingTest`, `CommandClientRecoveryTest` |
| Affected interfaces and counterpart owner | Android pairing client. Agent B keeps challenge issue, redeem and revocation. |
| Steps and independent expected outcome | Offer a public pairing link. Redeem consumed, expired and wrong-account fixtures. Deny overlay. Only a fresh accepted link proceeds. Typed use remains. |
| Actual observation and effect counts | Unit and MockWebServer fixtures passed. No phone was paired. APK was not installed. |
| Evidence class and redacted artifact reference | UNIT and PACKAGE. Emulator BLOCKED. |
| Candidate revision and configuration | `5df1f8b5d61d9d258ba1aef3f95b8270cb0b866e` |
| Finding, severity and affected scope | Client mapping is implemented. Live pairing, reconnect and revocation on a device remain open. |
| Repair revision and independent retest | `5df1f8b`. C has not retested. |
| Unresolved dependency and next executable action | Install on an authorized Android runtime, then pair disposable endpoints. |
| Safe pause and rollback boundary | APK not installed. Installed Windows app unchanged. |

## Other observed client work

- BX-024 stays PARTIAL. Installed hide, minimize, restore, stop, exit and sign-in were not rerun.
- AX-27.1 stays BLOCKED. The rebuilt debug APK was hashed and not installed.
- AX-27.4 stays open. No physical handset was used.

## Reconciliation

Parallel ledger `docs/parallel/native-ledger.csv` still has 2,339 assignment rows. Rows not listed below remain `NOT_RUN` unless this checkpoint updated them. No parallel row is `VERIFIED`.

- IMPLEMENTED_NOT_VERIFIED: AX-06.2, AX-08.2, AX-08.3, AX-09.1, BX-047, BX-048, BX-050, BX-066, AX-14.2, AX-14.3, AX-15.1, AX-15.3, AX-15.4, AX-27.3, BX-087
- BLOCKED: BX-024, AX-27.1, AX-27.2
- Central `docs/ax-current.csv` unchanged: VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18
- Installed, physical, second-monitor, NVDA, TalkBack, microphone, emulator and live pairing checks remain open
- Joint client/service runs with Agent B were not started
- Release recommendation: **NOT READY**

## Next independent action

Agent C can inspect `5df1f8b5d61d9d258ba1aef3f95b8270cb0b866e` and this checkpoint. Next blocked items need an authorized Android runtime that can boot, a microphone, or a paired disposable engine. Do not install the APK on a personal phone.

## Interface proposal

No shared service contract change. Android now reads existing pairing HTTP codes 409, 410 and 403. Certificate validation stays on. Agent B keeps challenge issue, redeem, revocation and planner schemas.
