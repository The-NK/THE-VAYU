// AX-27.3 Denied permissions do not crash or silently expand access.. Source lines 28559-28564.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-27.3",
  title: "Denied permissions do not crash or silently expand access.",
  sourceLines: "28559-28564",
  criterion: "  AX-27.3    Denied permissions do not crash or silently expand access.\n     Setting       Android lifecycle    /    Supplied criterion at L02558\n     Exercise      Deny overlay and microphone separately, background the app, then return to its typed interface.\n     Inspect       Record no crash, unauthorized service or resumed capture. Inspect the permission and notification state.\n     Retain        APK hash, Gradle logs, instrumentation results and platform identity.\n     Related       BX-087    CE-093    CE-094",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Denied permissions do not crash or silently expand access.",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
