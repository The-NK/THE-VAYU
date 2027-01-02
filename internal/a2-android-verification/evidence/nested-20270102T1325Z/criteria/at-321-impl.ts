// AT-321 Background stop. Source lines 61563-61568.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-321",
  title: "Background stop",
  sourceLines: "61563-61568",
  criterion: "AT-321: Background stop\n  Platform/scope: Android native service\n  Given: Active visible voice service\n  When: Use notification stop action\n  Then: Mic and service release\n  Required evidence: Service logs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Background stop",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
