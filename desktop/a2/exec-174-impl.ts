// EXEC-174 Upgrade retained data. Source lines 62984-62988.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-174",
  title: "Upgrade retained data",
  sourceLines: "62984-62988",
  criterion: "EXEC-174: Upgrade retained data\n  Setup and fixture: Previous test APK has sample notes\n  Operator or automated action: Install compatible candidate\n  Acceptance / failure boundary: No silent loss of state\n  Evidence to retain: Before/after data",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Upgrade retained data",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
