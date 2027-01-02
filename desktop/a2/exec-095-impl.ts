// EXEC-095 Cancel deep research. Source lines 62524-62528.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-095",
  title: "Cancel deep research",
  sourceLines: "62524-62528",
  criterion: "EXEC-095: Cancel deep research\n  Setup and fixture: Active multi-query job\n  Operator or automated action: Stop\n  Acceptance / failure boundary: Search ceases and previous revision retained\n  Evidence to retain: Task state",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Cancel deep research",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
