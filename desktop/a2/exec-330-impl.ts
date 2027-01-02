// EXEC-330 Cross-device handoff. Source lines 63894-63898.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-330",
  title: "Cross-device handoff",
  sourceLines: "63894-63898",
  criterion: "EXEC-330: Cross-device handoff\n  Setup and fixture: Paired test clients and non-sensitive task\n  Operator or automated action: Start on desktop, view on Android\n  Acceptance / failure boundary: Same authorized task state available; no private audio leakage\n  Evidence to retain: Two-device evidence",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Cross-device handoff",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
