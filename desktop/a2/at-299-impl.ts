// AT-299 Android arm64 build. Source lines 61431-61436.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-299",
  title: "Android arm64 build",
  sourceLines: "61431-61436",
  criterion: "AT-299: Android arm64 build\n  Platform/scope: Compose JNI and arm64 device\n  Given: CI runner with NDK\n  When: Assemble and inspect APK native libraries\n  Then: Correct ABI and signed artifact produced\n  Required evidence: Build log and APK manifest",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Android arm64 build",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
