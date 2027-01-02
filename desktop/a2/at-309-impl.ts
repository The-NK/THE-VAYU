// AT-309 Low-memory pressure. Source lines 61491-61496.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-309",
  title: "Low-memory pressure",
  sourceLines: "61491-61496",
  criterion: "AT-309: Low-memory pressure\n  Platform/scope: Windows Android and browser\n  Given: Device with constrained memory\n  When: Load pack and transcribe while multitasking\n  Then: Graceful failure or bounded resource use\n  Required evidence: Memory profile",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Low-memory pressure",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
