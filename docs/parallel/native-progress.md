# Agent A · Native product

Private checkpoint on the isolated Agent A Android worktree. The central AX ledger and historical ledgers were not changed. Release stays **NOT READY**.

## Snapshot

- Branch: `cursor/native-a-android-3c3f`
- Parent Agent A branch: `cursor/native-product-agent-a-3c3f`
- Common baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736` on `cursor/native-desktop-control-31a3`, targeting `vayu/private-voice` at `6ca196ed583eddee9a299c8ea0ffe3032bd6d433`
- Starting head this continuation: `d46387c76d59933315e0f57083baa01de5d0dac1`
- Tested product revision: `0cc04ef267e285f023515a974526deb8ca3080e5`
- Documentation revision: this checkpoint commit, recorded after the product commit
- Runner: Windows Server 2022 VM. Rechecked this continuation: no microphone, no Android device, no emulator binary, no AVD, no system image. `Win32_Processor.VirtualizationFirmwareEnabled` was False.
- Toolchain observed this run: OpenJDK 21.0.13, Android SDK at `C:\Users\Docker\AppData\Local\Android\Sdk`, adb from platform-tools, aapt and apksigner from build-tools
- Installed app: not replaced. APK was not installed.
- Wake stays off. Earlier wake measurements remain below the 90% / 5% bar. Android sources contain no wake path. Wake was not enabled.
- Untouched: Agent B branch, backend policy, `docs/ax-current.csv`, historical ledgers, installed binary, shared checkout, security worktree, merge, deploy, publish

## Android slice · remaining client checks

Client-only. No Agent B service contract was changed.

Continued from the previous Android checkpoint. Environment recheck found no authorized emulator or device, so install and runtime UI checks stayed blocked. Remaining unit, static and local client checks continued.

Reproduced defect:

- After a lost `/commands` reply, retrying the same typed command sent a new `Idempotency-Key`. The first observed key ended in `df`; the retry key ended in `0f`. The engine already deduplicates a repeated key, so a new key could create a second job.

Repair in `0cc04ef`:

- A lost reply keeps the original command text and key.
- Retrying that same text reuses the key.
- A different command uses a new key.
- A 401 clears the pending key. A later unpaired submit does not reach `/commands`.

## Observed this run

These are unit, package, static and environment observations. They are not emulator or handset evidence.

| Check | Result |
| --- | --- |
| Independent rerun at `8ccc1bd` | `testDebugUnitTest --rerun-tasks` passed: 41 tests, 0 failures, 1 skipped |
| Independent recheck at `d46387c` | `testDebugUnitTest --rerun-tasks --offline` reported 45 tests, 0 failures, 1 skipped (`EnginePairingTest.liveEngine`) |
| Local unit tests after remaining client checks | 50 tests, 0 failures, 0 skipped. `EnginePairingTest.liveEngine` was excluded because it grants every approval and dispatches commands. |
| Lost-reply retry before repair | Same command sent two different idempotency keys |
| Lost-reply retry after repair | Same command reused the first key. A different command used a new key. |
| Revoked session | First `/commands` returned 401. A later submit did not send a second `/commands` request. |
| Lost confirmation reply | MockWebServer disconnect left the card uncertain. `/tasks/t1/confirm` was sent once. |
| Lost cancel reply | MockWebServer disconnect left the task executing. The stop was not invented. `/tasks/t1/cancel` was sent once. |
| Lost plan execute reply | MockWebServer disconnect left the card uncertain. `/tasks/t1/execute` was sent once. |
| Lost verify reply | MockWebServer disconnect kept the uncertain card. `/tasks/t1/verify` was sent once. `/commands` was not resent. |
| Lost undo reply | MockWebServer disconnect left the completed card unchanged. `/tasks/t1/undo` was sent once. |
| Unverified local card | Check on an `offline_` card sent no `/verify` request. |
| Lost pairing reply | Redeem disconnect left the client unpaired. |
| Microphone access lost in the view model | The typed draft stayed. A late transcript was ignored. No microphone hardware was used. |
| Revoked cancel or confirm | Mock 401 signed the client out. A later submit did not send a second `/commands` request. |
| Debug APK | SHA-256 `438FD86FB6AF8B8B23D18987FFF6BD1FB63E2B9D7F36A389F7F7DFA3B4AD540C`, 17841722 bytes, package `com.vayu.agent` version `0.4.0` / versionCode 4, minSdk 26, targetSdk 35, Android Debug signer. `apksigner` verified v2. Product code was unchanged. A Gradle `--rerun-tasks` rebuild left the same hash. The APK was not installed. |
| APK secret scan | No `VAYU_PAIRING_KEY`, private-key header, or API-key string in unpacked debug APK contents |
| Manifest | `usesCleartextTraffic=false`. Overlay remains optional. |
| Wake source scan | No wake, hotword or always-listen path in Android main sources. This is not the AX-14.4 exercise. |
| `adb devices` | Listed no device. APK was not installed. |
| Emulator | BLOCKED. `emulator.exe` absent, no AVD, no system image, firmware virtualization disabled. Emulator was not started. |
| Microphone | Rechecked. Zero `Win32_SoundDevice` entries. Capture was not observed. |
| Device UI | Not observed |
| Wake | Left off |
| PR CI | Workflows in this repository run on `main` and `vayu/private-voice`. No check runs were reported for this PR head. |

## Checkpoint · AX-14.1 / AX-14.4 wake remains off

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-14.1 AX-14.4 lead A; J11 |
| Initial symptom and working control | Earlier wake measurements missed 90% / 5%. Wake stays off. |
| Source and test locations | AX-14.4 exercise was not run. A source scan is not that exercise. |
| Affected interfaces and counterpart owner | Wake fallback after a failed threshold. Joint observation still required. |
| Steps and independent expected outcome | Disable wake after a failed threshold run, then begin an explicit push-to-talk request. Capture begins only on that gesture. The failed wake path stays disabled. |
| Actual observation and effect counts | The AX-14.4 exercise was not run. This VM has no microphone and no Android runtime. Held-out clips were not scored. |
| Evidence class and redacted artifact reference | BLOCKED. Not wake-corpus, push-to-talk or microphone evidence. |
| Candidate revision and configuration | `0cc04ef267e285f023515a974526deb8ca3080e5` |
| Finding, severity and affected scope | AX-14.4 stays BLOCKED. A missing wake path in Android sources does not satisfy the required exercise. |
| Repair revision and independent retest | No wake enablement. C has not independently observed this checkpoint. |
| Unresolved dependency and next executable action | Score the frozen wake configuration on held-out clips. After that failed or passing gate, disable wake and observe explicit push-to-talk on an authorized runtime with a microphone. Do not enable wake. |
| Safe pause and rollback boundary | Wake remains off. Installed app unchanged. |

## Checkpoint · AX-15.4 lost reply retry

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-15.4 lead A; J12 |
| Initial symptom and working control | Retry after a lost reply issued a new idempotency key |
| Source and test locations | `VayuRepository.kt`, `CommandViewModel.kt`, `CommandClientRecoveryTest.retryingALostReplyReusesTheSameCommandKey` |
| Affected interfaces and counterpart owner | Android client command key. Agent B already deduplicates a repeated key. |
| Steps and independent expected outcome | Lose the first command reply, retry the same text, compare keys. One key. A different text uses a new key. |
| Actual observation and effect counts | Before repair, two keys. After repair, one key for the same text. Desktop effect counts were not observed. |
| Evidence class and redacted artifact reference | UNIT / MockWebServer. Not a paired-device observation. |
| Candidate revision and configuration | `0cc04ef267e285f023515a974526deb8ca3080e5` |
| Finding, severity and affected scope | Client retry identity is repaired in unit tests. Live reconnect remains open. |
| Repair revision and independent retest | `0cc04ef`. C has not retested. |
| Unresolved dependency and next executable action | Lose a final reply on a paired disposable engine and count PC effects. |
| Safe pause and rollback boundary | Revert `0cc04ef`. APK not installed. |

## Other observed client work

- AX-14.4 is BLOCKED. The required exercise was not run: disable wake after a failed threshold run, then begin an explicit push-to-talk request and observe that capture begins only on that gesture. A source scan is not that exercise. Missing a failed threshold run, an authorized Android runtime, and a microphone. Wake stayed off.
- AX-15.1 client mapping of consumed, expired and wrong-account codes remains unit-only.
- AX-15.2 / AX-15.3 remain unit-only. Overlay and microphone denial on a device were not observed.
- Lost confirmation, cancel, plan execute, verify and undo replies stayed unverified in unit tests and were not retried. A 401 on cancel or confirm signed the mock session out.
- AX-27.1 stays BLOCKED. The existing debug APK was hashed and not installed.
- AX-27.4: no physical handset. Bluetooth, TalkBack and battery fields stay open.
- BX-024 stays BLOCKED. The ledger status is BLOCKED. Installed hide, minimize, restore, stop, exit and sign-in were not rerun. The row was not upgraded. Historical PARTIAL labels in central and historical files were left unchanged.

## Reconciliation

Parallel ledger `docs/parallel/native-ledger.csv` still has 2,339 assignment rows. No parallel row is `VERIFIED`.

- IMPLEMENTED_NOT_VERIFIED: AX-06.2, AX-08.2, AX-08.3, AX-09.1, BX-047, BX-048, BX-050, BX-066, AX-14.2, AX-14.3, AX-15.1, AX-15.2, AX-15.3, AX-15.4, AX-27.3, BX-086, BX-087
- BLOCKED: BX-024, AX-14.1, AX-14.4, AX-27.1, AX-27.2, AX-27.4
- Central `docs/ax-current.csv` unchanged
- Installed, physical, microphone, emulator and live pairing checks remain open
- Release recommendation: **NOT READY**

## Next independent action

Agent C can inspect `0cc04ef267e285f023515a974526deb8ca3080e5` and this checkpoint. AX-14.4 stays blocked until a failed threshold run, then explicit push-to-talk, can be observed on an authorized runtime with a microphone. BX-024 stays BLOCKED until hide, minimize, restore, stop, exit and sign-in can be observed. Do not enable wake. Do not install the APK on a personal phone. Do not run `EnginePairingTest.liveEngine` against a live engine from this checkpoint.

## Interface proposal

No shared service contract change. Android now reuses the existing `Idempotency-Key` header when the same unverified command is retried. Certificate validation stays on.
