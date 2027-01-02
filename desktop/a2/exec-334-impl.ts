// EXEC-334 Manual accessibility. Source lines 63919-63923.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-334",
  title: "Manual accessibility",
  sourceLines: "63919-63923",
  criterion: "EXEC-334: Manual accessibility\n  Setup and fixture: No NVDA or TalkBack actual record\n  Operator or automated action: Evaluate manual test\n  Acceptance / failure boundary: Not falsely marked verified\n  Evidence to retain: Evidence status",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Manual accessibility",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
