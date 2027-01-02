// EXEC-108 Disconnected inference. Source lines 62599-62603.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-108",
  title: "Disconnected inference",
  sourceLines: "62599-62603",
  criterion: "EXEC-108: Disconnected inference\n  Setup and fixture: Verified pack installed\n  Operator or automated action: Disable network then decode\n  Acceptance / failure boundary: Local recognition works without API key\n  Evidence to retain: Network trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Disconnected inference",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
