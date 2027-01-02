// AT-047 Overlay permission revoked. Source lines 58704-58709.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-047",
  title: "Overlay permission revoked",
  sourceLines: "58704-58709",
  criterion: "AT-047: Overlay permission revoked\n  Platform/scope: Android\n  Given: Overlay is running\n  When: Revoke overlay permission\n  Then: Floating UI removed safely, app still usable\n  Required evidence: Lifecycle trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Overlay permission revoked",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
