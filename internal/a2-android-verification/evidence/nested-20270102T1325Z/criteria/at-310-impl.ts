// AT-310 Offline end-to-end. Source lines 61497-61502.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-310",
  title: "Offline end-to-end",
  sourceLines: "61497-61502",
  criterion: "AT-310: Offline end-to-end\n  Platform/scope: Windows Android and browser\n  Given: Installed models and network disabled\n  When: Record edit and save transcript\n  Then: No cloud request required for the local workflow\n  Required evidence: Offline demonstration",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Offline end-to-end",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
