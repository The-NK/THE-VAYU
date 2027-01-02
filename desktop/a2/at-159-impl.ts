// AT-159 Manual TalkBack audit. Source lines 59675-59680.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-159",
  title: "Manual TalkBack audit",
  sourceLines: "59675-59680",
  criterion: "AT-159: Manual TalkBack audit\n  Platform/scope: Android\n  Given: Actual app running with TalkBack\n  When: Navigate orb/main app and permission controls\n  Then: All required controls labeled, operable and discoverable\n  Required evidence: Manual device audit",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Manual TalkBack audit",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
