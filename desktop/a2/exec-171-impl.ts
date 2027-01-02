// EXEC-171 Unit suite. Source lines 62969-62973.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-171",
  title: "Unit suite",
  sourceLines: "62969-62973",
  criterion: "EXEC-171: Unit suite\n  Setup and fixture: Native Android code checked out\n  Operator or automated action: Run existing unit tests\n  Acceptance / failure boundary: Exact counts and failure details\n  Evidence to retain: JUnit XML",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Unit suite",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
