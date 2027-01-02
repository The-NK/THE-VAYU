// AT-326 NVDA walkthrough. Source lines 61593-61598.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-326",
  title: "NVDA walkthrough",
  sourceLines: "61593-61598",
  criterion: "AT-326: NVDA walkthrough\n  Platform/scope: Windows NVDA Android TalkBack web\n  Given: Installed Windows client with NVDA\n  When: Navigate pairing composer settings and approval\n  Then: Correct order and understandable announcements\n  Required evidence: Manual reviewer log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "NVDA walkthrough",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
