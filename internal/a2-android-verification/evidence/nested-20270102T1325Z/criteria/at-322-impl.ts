// AT-322 Battery restrictions. Source lines 61569-61574.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-322",
  title: "Battery restrictions",
  sourceLines: "61569-61574",
  criterion: "AT-322: Battery restrictions\n  Platform/scope: Android native service\n  Given: Battery saver enabled\n  When: Run a normal task and pause\n  Then: User sees actual limitations; no bypass\n  Required evidence: Device checklist",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Battery restrictions",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
