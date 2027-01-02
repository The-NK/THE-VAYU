// EXEC-150 Offline browser. Source lines 62844-62848.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-150",
  title: "Offline browser",
  sourceLines: "62844-62848",
  criterion: "EXEC-150: Offline browser\n  Setup and fixture: Cache and model ready\n  Operator or automated action: Disconnect network and decode\n  Acceptance / failure boundary: No external inference request\n  Evidence to retain: Network log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Offline browser",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
