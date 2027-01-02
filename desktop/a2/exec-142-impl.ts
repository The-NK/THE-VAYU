// EXEC-142 Background service. Source lines 62799-62803.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-142",
  title: "Background service",
  sourceLines: "62799-62803",
  criterion: "EXEC-142: Background service\n  Setup and fixture: Active visible voice mode\n  Operator or automated action: Switch apps and stop via notification\n  Acceptance / failure boundary: Mic released as expected\n  Evidence to retain: Service logs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Background service",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
