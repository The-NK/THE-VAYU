# A2 Ubuntu Android handoff

Sanitized handoff for accelerated Android verification. No credentials, tokens, pairing keys, or personal data are included.

## Revisions

- Product freeze: `0a38194b309ce4bf25ed56f724b4110e284b2e5d`
- A2 branch: `cursor/vayu-d11-a2-balanced-6d7a`
- Record the checked-out commit with `git rev-parse HEAD`. This handoff was first published from A2 checkpoint `cd98d01ff85112a2a76e7c1a1b3e17b047218a07`.
- Pull request: https://github.com/The-NK/THE-VAYU/pull/11
- Base branch: `cursor/native-product-agent-a-be14`
- On the A2 branch, `android/`, `backend/`, `desktop/src`, and `desktop/src-tauri` match the freeze. A2 records live under `desktop/a2`.
- Check out the A2 branch and record the exact commit SHA used for the run. Do not edit reserved product files, including `android/`, `backend/`, and the existing workflows `ci.yml` and `native-builds.yml`.

## What this Windows run already recorded

These are local results, not emulator or device results.

- Debug APK assembled: `android/app/build/outputs/apk/debug/app-debug.apk`
- APK SHA-256: `d66ee6c4a71115cf9054ad40a09bd9d8fa9dfc7f0104b9dc7cb41ca039ae965c`
- versionName `0.4.0`, versionCode `4`, signer `CN=Android Debug`
- ABI metadata: arm64-v8a, armeabi-v7a, x86, x86_64
- Permissions declared: INTERNET, RECORD_AUDIO, POST_NOTIFICATIONS, FOREGROUND_SERVICE, FOREGROUND_SERVICE_SPECIAL_USE, SYSTEM_ALERT_WINDOW
- `allowBackup=false`, `usesCleartextTraffic=false`
- `:app:lintDebug` finished with 0 errors and 38 warnings
- `:app:testDebugUnitTest` did not run. `AnswerFormatTest.kt:33` fails to compile because a Kotlin raw string treats `$$E` as a template. Zero JUnit results. Do not edit that file from this handoff.
- No JNI source, `external fun`, or JNI test was found under `android/`
- NDK was not required for the local debug assemble
- Pairing replay was checked on the local engine API only. That is not an Android install result.

## Boundaries

- Use an Ubuntu emulator only if that host can actually start one. Label every result as emulator evidence.
- Do not call an emulator result a physical-device result.
- Do not start Firebase Test Lab from this handoff. Those checks stay unresolved until a separate authorized run.
- Do not merge, deploy, or publish.
- Do not paste secrets into chat. Generate any local pairing key on the Ubuntu host and do not print it.
- Windows and browser checks stay with the Windows A2 run. This handoff is only for Android emulator or Android device observation.

## Required fixtures

- JDK 17 for the Android Gradle compile target. The wrapper is Gradle 8.10.2.
- Android SDK platform 35, build-tools 35, and platform-tools.
- A debug-signed APK built from the checked-out revision.
- An Android emulator image at API 26 or newer, with the emulator ABI matching the APK.
- For TalkBack rows: TalkBack enabled on that emulator or device, plus a recorded checklist. An emulator TalkBack pass is not a physical TalkBack pass.
- For pairing rows: a local engine reachable from the emulator, HTTPS trust material generated on that host, and a one-time challenge. Do not reuse or print a pairing key from another machine.
- For overlay rows: overlay permission granted and denied as separate cases.
- For microphone rows: emulator microphone permission granted, denied, and revoked. Synthetic permission changes are not a physical microphone result.
- Physical-phone rows stay unresolved if only an emulator is available.

## Test instructions

1. Record host, emulator image, API level, ABI, and the product commit SHA.
2. Build with `./gradlew assembleDebug` from `android/`. Record the APK SHA-256.
3. Run `./gradlew testDebugUnitTest` and record the compile failure or the JUnit counts. Do not patch `android/` to force a pass.
4. Install the debug APK on the emulator. Record `adb` install output and the package version.
5. Launch the app. Record first-launch screens and permission prompts.
6. Exercise only the IDs below. For each ID, keep the original criterion, the executed steps, the revision, the evidence, the result, and the next step.
7. Keep emulator, physical-device, and Test Lab evidence separate.
8. Return the result table. Do not mark ledger rows verified.

## Android-specific unresolved IDs

AT-323 is omitted here because the local engine API replay check passed. That pass is not an Android install result.

### Emulator install, launch, overlay, lifecycle, and pairing

AT-020, AT-045, AT-046, AT-047, AT-048, AT-098, AT-287, AT-288, AT-299, AT-301, AT-308, AT-309, AT-310, AT-320, AT-321, AT-322, AT-368, AX-27.3, EXEC-143, EXEC-169, EXEC-174, EXEC-181, EXEC-311, EXEC-330, WQ-393, WQ-394, WQ-395, WQ-396, WQ-397, WQ-398, WQ-399, WQ-400, WQ-401, WQ-402, WQ-403, WQ-404, WQ-405, WQ-406, WQ-407, WQ-408, WQ-409, WQ-410, WQ-411, WQ-412, WQ-413, WQ-414, WQ-415, WQ-416, WQ-417, WQ-418, WQ-419, WQ-420, WQ-421, WQ-422, WQ-423, WQ-424, WQ-433, WQ-434, WQ-435, WQ-436, WQ-437, WQ-438, WQ-439, WQ-440

Notes:

- AT-098 needs install, launch, permissions, and basic voice/text observation. The Windows run only assembled the APK.
- AT-299 still needs a CI or NDK arm64 inspection and an arm64 device or emulator load. The local APK already contains `lib/arm64-v8a/libandroidx.graphics.path.so`.
- EXEC-169 needs a clean Android CI dependency report. A local graph resolution is not that result.
- AT-368 web render at 130 percent was observed on the Windows Edge client. The Android render is still open. Telugu is not a display locale on the freeze client.
- EXEC-140 stays unresolved: no JNI bridge was found, and unit tests did not compile. An emulator does not create that missing test.
- Cross-device rows also need a Windows client. An Android emulator alone cannot close them.

### TalkBack

AT-159, AT-274, AT-326, AT-327, AT-328, EXEC-193, EXEC-197, EXEC-334, WQ-449, WQ-450, WQ-451, WQ-452, WQ-453, WQ-454, WQ-455, WQ-456

AT-326 and AT-328 also name Windows NVDA and web. An Android TalkBack run covers only the Android part.

### Physical phone still required

These criteria ask for a physical phone, physical recording, hardware microphone change, or device battery. Leave them unresolved if the Ubuntu host has only an emulator.

AT-289, AT-300, EXEC-154, EXEC-173, WQ-097, WQ-098, WQ-099, WQ-100

## Suggested command record

```text
git rev-parse HEAD
./gradlew assembleDebug testDebugUnitTest --no-daemon
sha256sum app/build/outputs/apk/debug/app-debug.apk
adb devices
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb shell dumpsys package com.vayu.agent
```

Record failures exactly. Do not infer a pass from a successful install alone.
