// EXEC-126 Ambiguous amount. Source lines 62704-62708.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-126",
  title: "Ambiguous amount",
  sourceLines: "62704-62708",
  criterion: "EXEC-126: Ambiguous amount\n  Setup and fixture: Speech confuses 15 and 50\n  Operator or automated action: Prepare consequential action\n  Acceptance / failure boundary: Require user review before approval\n  Evidence to retain: Approval trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Ambiguous amount",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
