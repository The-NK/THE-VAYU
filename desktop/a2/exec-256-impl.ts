// EXEC-256 User disabled channel. Source lines 63464-63468.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-256",
  title: "User disabled channel",
  sourceLines: "63464-63468",
  criterion: "EXEC-256: User disabled channel\n  Setup and fixture: Notification permission denied\n  Operator or automated action: Finish task\n  Acceptance / failure boundary: In-app status still available\n  Evidence to retain: UI",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "User disabled channel",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
