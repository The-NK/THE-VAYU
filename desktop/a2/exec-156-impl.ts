// EXEC-156 Offline quality. Source lines 62879-62883.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-156",
  title: "Offline quality",
  sourceLines: "62879-62883",
  criterion: "EXEC-156: Offline quality\n  Setup and fixture: Network disabled with packs installed\n  Operator or automated action: Repeat subset\n  Acceptance / failure boundary: Local accuracy measured without API dependency\n  Evidence to retain: Offline logs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Offline quality",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
