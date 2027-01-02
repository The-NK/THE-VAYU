// EXEC-138 UI responsiveness. Source lines 62774-62778.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-138",
  title: "UI responsiveness",
  sourceLines: "62774-62778",
  criterion: "EXEC-138: UI responsiveness\n  Setup and fixture: Decode a long test segment\n  Operator or automated action: Use settings while active\n  Acceptance / failure boundary: No blocked main event loop beyond measured target\n  Evidence to retain: Latency profile",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "UI responsiveness",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
