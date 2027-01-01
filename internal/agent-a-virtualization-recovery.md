# Agent A virtualization recovery

Release stays **NOT READY**. This record covers the resume from pause head `88a1f9615c83a2f95c0ad2a8e259c0745faeb4a2`. No merge, deploy, wake enable, owner-app replacement, or ledger row marked verified.

## Branch

- Branch: `cursor/native-product-agent-a-be14`
- Pause head confirmed before edits: `88a1f9615c83a2f95c0ad2a8e259c0745faeb4a2`
- Previous product head: `c854c26bc2d1d5d8ddd2b382269887bd9fd5a0d4`
- Product head after empty states: `963a84c044083b937b761b5a2a9ba888f8193673`
- Product head after tray, drag-cancel, and security-fetch repairs: `375fd4e4a3bb1e15f9f843106c0503bb23882402`
- Product head after failed-action banners and startup size guard: `4b7f010bd3fe763723f4bf5cf4026dae99dc08fe`
- Diamond 11 kit and master files were still absent. Contract text, the native ledger, and Agent A checkpoints were used.

## Host capabilities observed

- Host: Cloud Hypervisor, Intel Xeon Platinum 8488C
- `HyperVisorPresent`: True
- `VirtualizationFirmwareEnabled`: False
- `VMMonitorModeExtensions`: False
- `SecondLevelAddressTranslationExtensions`: False
- Session is not elevated. DISM and optional-feature queries required elevation.
- WHPX could not be confirmed. The emulator acceleration check failed independently of that query.
- WSL is not installed.
- Docker Desktop 4.103.0 installed. `docker version` showed client 29.10.2. `docker info` did not return a daemon within 20 seconds. No image was built or published.

## Android runtime

Restored user SDK at `%LOCALAPPDATA%\Android\Sdk`:

- platform-tools, platforms;android-35, build-tools;35.0.0 and 34.0.0, emulator 37.3.10
- system image `android-35;google_apis;x86_64`
- AVD `vayu_api35`

`emulator-check accel` and `emulator -accel-check` both returned: virtualization extension is not supported.

Accelerated boot of `vayu_api35` failed:

`ERROR | x86_64 emulation currently requires hardware acceleration!`

`adb devices` listed no device. The APK was not installed.

Debug APK `assembleDebug` succeeded. SHA-256 `348CB7EE55D087FCE369CAE6A055F469FB6D5199186D53F0D12CE9196F975FEA`, 17806569 bytes. This is a package hash, not an install observation.

`testDebugUnitTest --rerun-tasks`: 163 tests, 0 failures, 1 skip. Unit evidence only.

AX-27.1 stays `BLOCKED`. Emulator evidence was not obtained, and emulator evidence would still not be physical-phone evidence.

## Native checks

MSVC `link.exe` is still absent. winget could not install Visual Studio Build Tools without an applicable installer.

GNU rerun:

`cargo +stable-x86_64-pc-windows-gnu test --manifest-path desktop/src-tauri/Cargo.toml --bin vayu-desktop`

59 passed, 0 failed, 38 ignored. Native sources were unchanged from the pause. The native orb window was not observed. `live_9` stays 100 ms. The live suite was not rerun.

## Browser and client checks

Previous `c854c26` passes remain historical evidence for that revision: session-state 31, security-client 45, voice gates 58.

On `963a84c`:

- typecheck passed
- session-state first run failed only the first case on the 5000 ms timeout; immediate rerun passed 32
- security-client passed 45
- voice gates passed 58; wake stayed off; stand-in recognition is not microphone evidence
- Diamond passed on `http://127.0.0.1:8080`, bundle `index-DGIixkT4.js`

`963a84c` shows a missing search-provider status, an unavailable search provider, an unreachable phone link, and an empty paired-device list.

## Ledger

Seven Agent A rows moved `NOT_RUN` to `IMPLEMENTED_NOT_VERIFIED` with browser stand-in evidence on `963a84c`:

- AT-017
- AT-040
- R12.04
- R12.05
- R12.07
- R12.08
- R74.02

Agent A now leads 1346 `NOT_RUN`, 32 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is `VERIFIED`. Central AX and historical ledgers were not changed.

## Still blocked

- Accelerated Android emulator: virtualization extensions are not exposed
- Docker daemon did not answer
- Microphone, second display, NVDA, TalkBack, real lock screen, real presentation mode
- `VAYU_TESTER_KEY` unset
- Research cancel still needs Agent B. `/research/query` still returns the research id only when the request finishes.

## Recheck after empty states

Host virtualization stayed unavailable. Firmware virtualization, VMX, and SLAT remained false. `emulator -accel-check` still reported that the virtualization extension is not supported. `adb devices` listed no device. Docker `info` timed out again. WSL printed no usable status. The APK was not installed.

## Product repairs on `375fd4e`

- Tray labels follow `en`, `en-XA`, and `ar-XA`. English labels stay `Open Vayu`, `Show or hide floating control`, `Stop and turn off PC control`, and `Quit Vayu`. The main window sends the display locale through `tray_locale`. The native tray was not observed.
- The PC-permission notice uses the display catalog. English text stays `Grant PC control in Permissions first.`
- A failed drag cancel keeps the start place so a later cancel can try again. The native orb window was not observed.
- A failed Android `fetchSecurityStatus()` returns null instead of an empty dashboard.

Checks on `375fd4e`:

- typecheck passed
- session-state passed 32
- security-client passed 45
- security-native passed 5
- voice gates passed 58; wake stayed off
- cargo GNU: 61 passed, 38 ignored
- Android unit tests: 164 tests, 0 failures, 1 skip
- debug APK SHA-256 `8CF9B6CF994CA36CBCA4CDBC8B732A24F8C767EDBA5176B38E92F13282E202B4`, 17806569 bytes; not installed

The ledger was not updated. Agent A remains 1346 `NOT_RUN`, 32 `IMPLEMENTED_NOT_VERIFIED`, and 2 `BLOCKED`. No row is `VERIFIED`.

## Product repairs on `4b7f010`

- A failed Android memory wipe keeps stored memory and says the wipe did not finish.
- A failed Safety toggle keeps the previous grant and says the change did not finish.
- The settings playback sample follows the display locale. English stays `Vayu voice playback check.`
- A failed startup orb size does not show the orb. The native orb window was not observed.

Checks on `4b7f010`:

- typecheck passed
- session-state passed 32
- cargo GNU: 62 passed, 38 ignored
- Android unit tests: 166 tests, 0 failures, 1 skip
- debug APK SHA-256 `B076FC88E17A12D25EBCC108F6813D22016AC5BC2E2DAA4619E5EB18A7AC073A`, 17916731 bytes; not installed

The ledger was not updated.

## Next

Continue independently achievable Agent A work. Do not re-probe the emulator unless the host virtualization state changes. Do not install the APK without a running disposable emulator. Do not claim Agent C acceptance.
