// EXEC-197 Accidental activation. Source lines 63119-63123.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-197",
  title: "Accidental activation",
  sourceLines: "63119-63123",
  criterion: "EXEC-197: Accidental activation\n  Setup and fixture: TalkBack focus moves onto speak control\n  Operator or automated action: Navigate without activating\n  Acceptance / failure boundary: No recording until explicit action\n  Evidence to retain: Interaction trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Accidental activation",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
