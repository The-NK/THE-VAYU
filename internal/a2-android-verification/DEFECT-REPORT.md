# Defect report for A1 and A2

Date (UTC): 2027-01-02
Worker branch: `cursor/vayu-a2-android-verification-ed5b`
A2 handoff SHA: `5e47abef44add20c32a08077a42d4a1f361af2b3`
Follow-up base SHA: `93f0e0b5c4a3abb526339df2f62a6a3017e6cd6f`
Current A2 tip: `19d1d5ae31f13baa5b440830c95d841b6e73abc7`
Android tree: `8f05ee59c09034958e8cfe6099b8f72c9142678e`
APK SHA-256: `7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8`
Corrected APK: none. A2 android tree is unchanged. A1 `cursor/native-product-agent-a-be14` android tree is the same. A1 `cursor/native-product-agent-a-3c3f` android tree is `3885d96ffb59fbfaa76e48fc73b6c9ff04c9e7fa`; that tree was not built or installed on this pass.

A1 and A2 branches were not edited. `android/` was not patched. No row is marked verified.

Previous environment defect `ENV-ANDROID-KVM-001` applied to earlier VMs without `/dev/kvm`. This nested VM proved KVM usable and booted the accelerated emulator.

## AND-SAFETY-OVERLAY-CLIP-001

Result: FAIL_EMULATOR
Severity: product
Platform: Android emulator API 35 x86_64, Pixel 6 AVD `vayu_api35`

Observed:
- `SecurityPermissionsScreen` places a `LazyColumn` of permission rows, then a Display and orb section with Grant overlay / Show orb / Hide orb / Stop orb.
- The parent `Column` is not scrollable. The permission list fills the remaining height down to the bottom navigation.
- UI dumps and screenshots end at PC control. Overlay copy and buttons are absent from the hierarchy.
- After Settings showed Vayu Display over other apps Allowed, Safety still did not reveal Show orb.

Impact:
Overlay grant, deny explanation, show, hide, expand/collapse, and TalkBack overlay Stop cannot be exercised from the in-app Safety screen on this viewport.

Follow-up: four Safety swipes and searches for Display and orb / Grant overlay access / Show orb / Hide orb / Stop orb still found none of those controls. The dump ended at PC control. The regression test `test_safety_overlay_controls_reachable` failed on the current APK.

Evidence:
- `evidence/nested-20270102T1325Z/screenshots/pass4/safety-scrolled.png`
- `evidence/nested-20270102T1325Z/ui/pass6/safety-calendar.xml`
- `evidence/nested-20270102T1325Z/screenshots/pass5/overlay-settings.png`
- `evidence/followup-20270102T1426Z/screenshots/safety-final.png`
- `evidence/followup-20270102T1426Z/cases/followup-obs.json`
- `evidence/followup-20270102T1426Z/regression/unittest.txt`

## AND-UNITTEST-ANSWERFORMAT-001

Result: FAIL
Severity: test compile
Platform: local JDK 17 Gradle unit-test compile

Observed:
- `./gradlew assembleDebug testDebugUnitTest --no-daemon` assembled the debug APK.
- `:app:compileDebugUnitTestKotlin` failed: `AnswerFormatTest.kt:33:15 Unresolved reference 'E'.`
- The file was not patched.

Impact:
Zero JUnit results. EXEC-140 and other unit-test evidence remain unavailable.

Evidence:
- `evidence/nested-20270102T1325Z/gradle-assemble-test.txt`

## AND-LARGETEXT-SANDBOX-001

Result: FAIL_EMULATOR
Severity: product
Platform: Android emulator, font scale 1.3

Observed:
- `Sandbox Armed` clips into stacked fragments.
- The Open calendar suggestion is cut off.

Impact:
AT-328 / AT-368 required actions and status chrome are not fully visible at enlarged text.

Follow-up: Sandbox Armed bounds `[920,188][995,511]` (width 75, height 323). Open calendar was absent from the dump. Regression test `test_large_text_sandbox_and_calendar_not_clipped` failed.

Evidence:
- `evidence/nested-20270102T1325Z/screenshots/font-scale-130.png`
- `evidence/nested-20270102T1325Z/screenshots/pass5/font-home.png`
- `evidence/followup-20270102T1426Z/screenshots/font-home.png`
- `evidence/followup-20270102T1426Z/regression/font-130-sandbox-bounds.json`

## AND-VOICE-NOTICE-001

Result: FAIL_EMULATOR
Severity: product
Platform: Android emulator

Observed:
- In-app listening showed Listening quietly and the system microphone indicator.
- The notification shade showed no Vayu speech notification and no Stop action.

Impact:
EXEC-178 and AT-321 cannot be closed from this emulator run. The overlay stand-in notification did expose Hide and Stop. That notice is not a voice-service notice.

Follow-up recaptured Listening quietly. The shade still had no Vayu notice and no Stop. Regression test `test_listening_notification_includes_stop` failed.

Evidence:
- `evidence/nested-20270102T1325Z/screenshots/pass5/listening-active.png`
- `evidence/nested-20270102T1325Z/screenshots/pass6/listen-notif.png`
- `evidence/followup-20270102T1426Z/screenshots/retry/listen-dump.png`
- `evidence/followup-20270102T1426Z/screenshots/retry/listen-shade.png`
- `evidence/followup-20270102T1426Z/regression/listening-shade.txt`

## AND-MIC-BANNER-DUP-001

Result: observed defect
Severity: minor UI
Platform: Android emulator

Observed:
- With Safety microphone off, the home screen repeated `Enable microphone access in Safety to dictate. You can still type a command.`

Impact:
The deny message is duplicated. Listening stayed blocked and typing remained available.

Follow-up and the regression test counted the banner twice.

Evidence:
- `evidence/nested-20270102T1325Z/screenshots/pass8/speak-mic-off.png`
- `evidence/followup-20270102T1426Z/screenshots/mic-off-home.png`
- `evidence/followup-20270102T1426Z/regression/mic-off-banner-count.json`

## AND-OVERLAY-BRIDGE-001

Result: PARTIAL_EMULATOR
Severity: product
Platform: Android emulator API 35 x86_64, stand-in overlay start

Observed:
- Overlay hide on protected surfaces reads `OverlayForegroundTracker`, which is updated only from `VayuAccessibilityBridge` window-state events.
- Safety filters `android.accessibility` out of the permission list, so the in-app consent row is not shown.
- With the bridge off, a stand-in orb stayed visible and on-screen while `com.google.android.permissioncontroller` was focused.
- With a settings-put bridge enable, Permission manager hid the overlay (`isVisible=false`) and the screenshot showed no orb.

Impact:
Protected-surface hide depends on an accessibility bridge that Safety does not present. AT-048 remains partial. This is stand-in evidence, not a user-consent grant.

Evidence:
- `evidence/followup-20270102T1426Z/screenshots/retry/protected-permissions.png`
- `evidence/followup-20270102T1426Z/cases/retry/protected-windows-permissions.txt`
- `evidence/followup-20270102T1426Z/screenshots/final/bridge-permissions.png`
- `evidence/followup-20270102T1426Z/cases/final/bridge-windows-permissions.txt`

## AND-MIC-BANNER-STALE-001

Result: observed defect
Severity: minor UI
Platform: Android emulator

Observed:
- Safety Microphone & Voice was toggled on. The Safety switch stayed checked.
- Home still showed `Enable microphone access in Safety to dictate. You can still type a command.`
- Speak to Vayu still started listening (`Listening quietly...`). After timeout the UI returned Idle and the banner remained.
- `togglePermission` clears that banner only when the microphone grant is turned off. A later grant leaves the previous `statusBanner` in place.

Impact:
The home screen can tell the operator to enable Safety microphone after that grant is already on. AT-287 listening still ran. This is emulator evidence, not a physical microphone result.

Evidence:
- `evidence/followup-20270102T1426Z/screenshots/at287-at308/complete-safety-mic.png`
- `evidence/followup-20270102T1426Z/screenshots/at287-at308/complete-home.png`
- `evidence/followup-20270102T1426Z/screenshots/at287-at308/complete-during-listen.png`
- `evidence/followup-20270102T1426Z/screenshots/at287-at308/complete-listen-timeout.png`
- `evidence/followup-20270102T1426Z/ui/at287-at308/complete-during-listen.xml`

## Corrected APK retest

No corrected APK was available. The four verification-branch regression tests encode the current defect checks and failed on this APK. If a corrected APK appears later, reinstall it and rerun `internal/a2-android-verification/tests/test_current_apk_defects.py`.
