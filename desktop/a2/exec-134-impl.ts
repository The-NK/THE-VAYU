// EXEC-134 Clean host. Source lines 62754-62758.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-134",
  title: "Clean host",
  sourceLines: "62754-62758",
  criterion: "EXEC-134: Clean host\n  Setup and fixture: Install on test machine without compilers\n  Operator or automated action: Load installed speech model\n  Acceptance / failure boundary: No missing runtime dependency\n  Evidence to retain: Startup trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Clean host",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
