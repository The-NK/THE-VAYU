// EXEC-173 Install clean. Source lines 62979-62983.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-173",
  title: "Install clean",
  sourceLines: "62979-62983",
  criterion: "EXEC-173: Install clean\n  Setup and fixture: Physical compatible phone\n  Operator or automated action: Install APK and open app\n  Acceptance / failure boundary: First-launch settings and permission prompts correct\n  Evidence to retain: Device screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Install clean",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
