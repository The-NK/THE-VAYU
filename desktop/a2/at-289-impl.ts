// AT-289 Permission revoked. Source lines 61371-61376.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-289",
  title: "Permission revoked",
  sourceLines: "61371-61376",
  criterion: "AT-289: Permission revoked\n  Platform/scope: Desktop and Android microphone\n  Given: Running capture\n  When: Revoke microphone access in OS\n  Then: Capture ends and indicator clears\n  Required evidence: Physical test record",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Permission revoked",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
