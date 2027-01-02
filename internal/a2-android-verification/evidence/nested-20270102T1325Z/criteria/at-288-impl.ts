// AT-288 Device unplug. Source lines 61365-61370.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-288",
  title: "Device unplug",
  sourceLines: "61365-61370",
  criterion: "AT-288: Device unplug\n  Platform/scope: Desktop and Android microphone\n  Given: Active USB microphone\n  When: Unplug it during recognition\n  Then: Old capture closes and user sees device change\n  Required evidence: Device event trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Device unplug",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
