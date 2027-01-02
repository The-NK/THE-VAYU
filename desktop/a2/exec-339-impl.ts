// EXEC-339 Missing local artifact. Source lines 63949-63953.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-339",
  title: "Missing local artifact",
  sourceLines: "63949-63953",
  criterion: "EXEC-339: Missing local artifact\n  Setup and fixture: Handoff references local path absent elsewhere\n  Operator or automated action: Check committed evidence and request specific transfer\n  Acceptance / failure boundary: No invented file or stale claims\n  Evidence to retain: Recovery note",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Missing local artifact",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
