// AT-300 Rotation during speech. Source lines 61437-61442.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-300",
  title: "Rotation during speech",
  sourceLines: "61437-61442",
  criterion: "AT-300: Rotation during speech\n  Platform/scope: Compose JNI and arm64 device\n  Given: Physical Android device recording\n  When: Rotate then restore activity\n  Then: No duplicate audio stream and transcript preserved\n  Required evidence: Device recording and event logs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Rotation during speech",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
