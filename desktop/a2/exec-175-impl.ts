// EXEC-175 Overlay denial. Source lines 62994-62998.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-175",
  title: "Overlay denial",
  sourceLines: "62994-62998",
  criterion: "EXEC-175: Overlay denial\n  Setup and fixture: User rejects draw-over permission\n  Operator or automated action: Open Vayu orb feature\n  Acceptance / failure boundary: Alternative in-app assistant remains functional\n  Evidence to retain: UI state",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Overlay denial",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
