// EXEC-143 App update. Source lines 62804-62808.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-143",
  title: "App update",
  sourceLines: "62804-62808",
  criterion: "EXEC-143: App update\n  Setup and fixture: Old APK with installed pack\n  Operator or automated action: Install compatible update\n  Acceptance / failure boundary: Pack integrity verified or explicit re-download\n  Evidence to retain: State migration",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "App update",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
