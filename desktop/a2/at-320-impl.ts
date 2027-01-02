// AT-320 Overlay denial. Source lines 61557-61562.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-320",
  title: "Overlay denial",
  sourceLines: "61557-61562",
  criterion: "AT-320: Overlay denial\n  Platform/scope: Android native service\n  Given: Android user rejects draw-over permission\n  When: Open Vayu and use standard composer\n  Then: App continues without overlay\n  Required evidence: Device screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Overlay denial",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
