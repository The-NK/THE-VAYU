// EXEC-311 Real pairing. Source lines 63784-63788.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-311",
  title: "Real pairing",
  sourceLines: "63784-63788",
  criterion: "EXEC-311: Real pairing\n  Setup and fixture: Windows or Android test client joins staging\n  Operator or automated action: Pair and revoke device\n  Acceptance / failure boundary: Scoped device login and revocation verified\n  Evidence to retain: Device proof",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Real pairing",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
