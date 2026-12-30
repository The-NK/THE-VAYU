# Physical validation · Windows and Android

Use disposable test profiles and synthetic data. Never disable certificate verification, Play Protect or SmartScreen. Treat all three 0.4.0 outputs as test builds. Windows publisher signing is unverified. The debug APK is unsuitable for production. Keep original downloads separate from any rebuild.

## Baseline installation before staging

Download the MSI or EXE, APK and SHA256SUMS.txt from the verified 925eeb4 directory. In PowerShell open that directory and run the following for each selected file. Check against the independent [Actions run](https://github.com/The-NK/THE-VAYU/actions/runs/52691150434).

```powershell
Get-Content .\SHA256SUMS.txt | ForEach-Object {
  $hash,$file = $_ -split '\s+',2
  if (Test-Path -LiteralPath $file) {
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $hash) { throw "Hash mismatch $file" }
    Write-Output "Verified $file"
  }
}
```

Only continue for a file that printed Verified. For rebuilt files repeat with the new approved build's manifest.

**Windows 11 x64** — use an isolated physical test PC with Edge WebView2 Runtime installed. Disconnect any unrelated local service on port 8420. Run the following for the MSI. If Windows blocks installation, log the exact warning and stop. Only proceed with unsigned software when explicitly authorized on this test machine.

```powershell
$file = Resolve-Path .\Vayu_0.4.0_x64_en-US.msi
Get-AuthenticodeSignature $file | Select-Object Status,SignerCertificate
Start-Process msiexec.exe -ArgumentList "/i `"$file`"" -Wait -PassThru
```

Complete the wizard. Require exit 0 or handle 3010 with a reboot. Launch Start → Vayu and verify the pairing screen. Record version and any startup error. Test uninstall via Settings → Apps → Installed apps → Vayu → Uninstall and confirm no process or startup entry remains. Test the alternate installer separately on a reset profile using Get-AuthenticodeSignature .\Vayu_0.4.0_x64-setup.exe then Start-Process .\Vayu_0.4.0_x64-setup.exe -Wait. Do not install both at once. The original Windows build targets local loopback. Do not enter staging credentials.

**Android 8.0 or newer, API 26+** — on an authorized physical phone enable Developer options → USB debugging, connect by USB, verify the host fingerprint on the phone and authorize this workstation only. Use current Android SDK Platform Tools and Build Tools. Run in PowerShell with adb and apksigner on PATH.

```powershell
adb devices -l
$serial = Read-Host 'Authorized phone serial'
adb -s $serial shell getprop ro.build.version.sdk
adb -s $serial shell getprop ro.product.cpu.abilist
adb -s $serial shell pm list packages com.vayu.agent
apksigner verify --verbose --print-certs .\app-debug.apk
adb -s $serial install .\app-debug.apk
adb -s $serial shell am start -W -n com.vayu.agent/.MainActivity
```

Stop if the package already exists, signature verification fails or the phone is unauthorized. Require Success, launch status ok and Pair your device. The existing debug APK embeds an HTTP emulator URL and rejects it. Test launch only. Never enter a real key. A different debug signer requires a separate test device/profile or an approved removal of disposable test data. Never uninstall over real user data.

## Separate staging builds after approval

Use a clean checkout of 1dd1c46 for both candidate clients. The original 925eeb4 downloads do not contain one-time Android pairing or version enforcement. Use the approved private DNS name reachable through VPN on both devices. Confirm the certificate is trusted by the OS and Android app. Android may reject user-added roots. Use a system-trusted chain. Do not relax the network policy.

On Windows install Node 22, Rust stable MSVC, Visual Studio C++ Build Tools and WebView2 for the Tauri build. Node here is solely the existing frontend build tool. Use JDK 17 and SDK 35 for Android. Run from the repository root in PowerShell, stopping at any nonzero exit.

```powershell
$dnsName = Read-Host 'Approved staging DNS name only'
if ([Uri]::CheckHostName($dnsName) -ne 'Dns') { throw 'Expected DNS name' }
$origin = "https://${dnsName}:8443"
Invoke-RestMethod "$origin/health"
Invoke-RestMethod "$origin/ready"
$env:VITE_VAYU_ENGINE_URL = $origin
$env:VAYU_ENGINE_BASE_URL = $origin
Push-Location desktop
npm ci
npm run typecheck
cargo test --manifest-path src-tauri/Cargo.toml
npx --yes @tauri-apps/cli@2 build --bundles msi,nsis
Pop-Location
Push-Location android
.\gradlew.bat clean testDebugUnitTest assembleDebug --no-daemon
Pop-Location
Get-ChildItem desktop/src-tauri/target/release/bundle -Recurse -Include *.msi,*.exe | Get-FileHash
Get-FileHash android/app/build/outputs/apk/debug/app-debug.apk
```

Record actual tool versions, commit, certificate fingerprint, endpoint and new hashes. Use only these new packages for online testing. Repeat installation above after confirming the new hashes and signer. If pairing fails, check the VPN, hostname, certificate, build variables and CORS before attempting another connection.

## Physical test sequence on each device

1. Enter one deliberately invalid synthetic key. Require rejection with no token or secret displayed. On Windows enter the owner-issued **tester** key under Pairing key → Connect. Open Settings → Tools & devices → Create pairing challenge. Enter the displayed account ID and one-time code on Android within 120 seconds and tap Connect. Hide the code immediately. Verify reuse fails on a second disposable client. Check revocation in Tools & devices and re-pair with a new code. Never type the owner key into the phone. Confirm the owner vault is inaccessible. Record redacted screenshots only after clearing inputs.
2. In Ask submit “List events”. In Plan create a harmless synthetic proposal. Cancel it, switch modes, restart and confirm no action was applied. Verify a new session cannot approve stale work. Check the same synthetic note and task after engine restart and re-pairing. Confirm a separate account cannot see them.
3. Deny microphone permission first and confirm typing works. Then grant only while in use where supported. Start voice, speak “Please open my calendar”, stop and cancel. Repeat with Hindi and Telugu fixtures from the speech report. No actual command should run from a partial transcript. Record language, recognizer name, permission state, latency and transcript only for consented synthetic speech. Native recognizers may use network services. Keep external speech services disabled. A missing offline recognizer is a blocker.
4. During capture lock the screen, hide the app and terminate it in separate trials. Require capture and the OS mic indicator to stop. On Windows test orb drag across monitors at 100% and 150% scaling, keyboard Tab, Shift+Tab, Escape, Ctrl+K, NVDA reading order and reduced motion. On Android open Display & Floating Orb → Grant overlay access, enable only Vayu, return → Show orb, drag, rotate, Stop orb. Revoke Display over other apps while visible. Check TalkBack, large text, reduced animations and no obscured controls. Record missing controls as failures.
5. Disconnect VPN mid-request. Confirm actionable failure, no duplicate execution and no silent fallback. Restore VPN, rotate the tester key and restart the engine. Check the previous session and key are rejected. Verify the new key works. Review only redacted errors and timestamps.
6. After explicit permission to erase disposable test data, run adb -s $serial uninstall com.vayu.agent. Revoke USB debugging authorizations and disable debugging. Remove Windows test builds via Installed apps. Close test access.

For every trial record UTC, operator, device model, physical or emulator, OS build, app SHA-256, engine revision, synthetic fixture, expected and observed result, pass/fail/blocked and redacted evidence path. Never include device serials, keys, bearer headers or raw private audio.
