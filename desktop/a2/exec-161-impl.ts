// EXEC-161 Upgrade. Source lines 62909-62913.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-161",
  title: "Upgrade",
  sourceLines: "62909-62913",
  criterion: "EXEC-161: Upgrade\n  Setup and fixture: Prior installed version with synthetic state\n  Operator or automated action: Install candidate\n  Acceptance / failure boundary: Settings and state retained\n  Evidence to retain: Migration verification",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Upgrade",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
