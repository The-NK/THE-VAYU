// AT-327 TalkBack overlay. Source lines 61599-61604.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-327",
  title: "TalkBack overlay",
  sourceLines: "61599-61604",
  criterion: "AT-327: TalkBack overlay\n  Platform/scope: Windows NVDA Android TalkBack web\n  Given: Android device with TalkBack\n  When: Open orb and reach stop control\n  Then: Controls reachable with correct labels\n  Required evidence: Device video or checklist",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TalkBack overlay",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
