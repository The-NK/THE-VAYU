// AT-328 Large text. Source lines 61605-61610.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-328",
  title: "Large text",
  sourceLines: "61605-61610",
  criterion: "AT-328: Large text\n  Platform/scope: Windows NVDA Android TalkBack web\n  Given: System text size increased\n  When: Open native settings and approval dialogs\n  Then: No clipped required action\n  Required evidence: Screenshots",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Large text",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
