// EXEC-164 Monitor disconnect. Source lines 62929-62933.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-164",
  title: "Monitor disconnect",
  sourceLines: "62929-62933",
  criterion: "EXEC-164: Monitor disconnect\n  Setup and fixture: Orb on secondary monitor\n  Operator or automated action: Disconnect secondary display\n  Acceptance / failure boundary: Relocates to valid primary work area\n  Evidence to retain: Before/after coordinates",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Monitor disconnect",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
