// EXEC-178 Foreground notice. Source lines 63009-63013.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-178",
  title: "Foreground notice",
  sourceLines: "63009-63013",
  criterion: "EXEC-178: Foreground notice\n  Setup and fixture: Active speech service\n  Operator or automated action: Check notification shade\n  Acceptance / failure boundary: Accurate state and stop action shown\n  Evidence to retain: Screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Foreground notice",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
