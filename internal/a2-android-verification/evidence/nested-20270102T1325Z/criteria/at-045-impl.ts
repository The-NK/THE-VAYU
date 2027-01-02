// AT-045 Expand and collapse. Source lines 58692-58697.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-045",
  title: "Expand and collapse",
  sourceLines: "58692-58697",
  criterion: "AT-045: Expand and collapse\n  Platform/scope: Windows/Android\n  Given: Orb available\n  When: Expand panel, type draft, collapse and reopen\n  Then: Draft and task state preserved\n  Required evidence: UI sequence screenshots",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Expand and collapse",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
