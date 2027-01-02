// AT-046 Overlay denied. Source lines 58698-58703.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-046",
  title: "Overlay denied",
  sourceLines: "58698-58703",
  criterion: "AT-046: Overlay denied\n  Platform/scope: Android\n  Given: Overlay permission not granted\n  When: Toggle floating assistant\n  Then: Clear request explanation/alternative, no hidden overlay\n  Required evidence: Permission UI and main-app fallback",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Overlay denied",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
