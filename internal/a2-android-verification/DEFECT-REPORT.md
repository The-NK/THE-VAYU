# Defect report for A1 and A2

Date (UTC): 2027-01-02
Worker branch: `cursor/vayu-a2-android-verification-ed5b`
A2 handoff SHA: `5e47abef44add20c32a08077a42d4a1f361af2b3`
Android tree: `8f05ee59c09034958e8cfe6099b8f72c9142678e`
APK SHA-256: `7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8`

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

Evidence:
- `evidence/nested-20270102T1325Z/screenshots/pass4/safety-scrolled.png`
- `evidence/nested-20270102T1325Z/ui/pass6/safety-calendar.xml`
- `evidence/nested-20270102T1325Z/screenshots/pass5/overlay-settings.png`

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

Evidence:
- `evidence/nested-20270102T1325Z/screenshots/font-scale-130.png`
- `evidence/nested-20270102T1325Z/screenshots/pass5/font-home.png`

## AND-VOICE-NOTICE-001

Result: FAIL_EMULATOR
Severity: product
Platform: Android emulator

Observed:
- In-app listening showed Listening quietly and the system microphone indicator.
- The notification shade showed no Vayu speech notification and no Stop action.

Impact:
EXEC-178 and AT-321 cannot be closed from this emulator run. The overlay stand-in notification did expose Hide and Stop. That notice is not a voice-service notice.

Evidence:
- `evidence/nested-20270102T1325Z/screenshots/pass5/listening-active.png`
- `evidence/nested-20270102T1325Z/screenshots/pass6/listen-notif.png`

## AND-MIC-BANNER-DUP-001

Result: observed defect
Severity: minor UI
Platform: Android emulator

Observed:
- With Safety microphone off, the home screen repeated `Enable microphone access in Safety to dictate. You can still type a command.`

Impact:
The deny message is duplicated. Listening stayed blocked and typing remained available.

Evidence:
- `evidence/nested-20270102T1325Z/screenshots/pass8/speak-mic-off.png`
