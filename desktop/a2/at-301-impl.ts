// AT-301 OS termination. Source lines 61443-61448.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-301",
  title: "OS termination",
  sourceLines: "61443-61448",
  criterion: "AT-301: OS termination\n  Platform/scope: Compose JNI and arm64 device\n  Given: Listening service under lifecycle pressure\n  When: Stop app via OS and reopen\n  Then: Microphone released and state recovered safely\n  Required evidence: Service trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "OS termination",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
