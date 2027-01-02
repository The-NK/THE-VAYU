// EXEC-169 Dependency lock. Source lines 62959-62963.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-169",
  title: "Dependency lock",
  sourceLines: "62959-62963",
  criterion: "EXEC-169: Dependency lock\n  Setup and fixture: Clean Android CI runner\n  Operator or automated action: Resolve dependency graph\n  Acceptance / failure boundary: No undeclared or unexpected versions\n  Evidence to retain: Dependency report",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Dependency lock",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
