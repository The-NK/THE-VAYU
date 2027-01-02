// EXEC-181 Fresh pair. Source lines 63029-63033.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-181",
  title: "Fresh pair",
  sourceLines: "63029-63033",
  criterion: "EXEC-181: Fresh pair\n  Setup and fixture: Unpaired Android and trusted owner\n  Operator or automated action: Create and confirm challenge\n  Acceptance / failure boundary: Device receives its own scope\n  Evidence to retain: Pairing audit",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Fresh pair",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
