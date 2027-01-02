// EXEC-135 Repeated init. Source lines 62759-62763.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-135",
  title: "Repeated init",
  sourceLines: "62759-62763",
  criterion: "EXEC-135: Repeated init\n  Setup and fixture: Fifty decode session cycles\n  Operator or automated action: Measure native handle count\n  Acceptance / failure boundary: No uncontrolled leaks\n  Evidence to retain: Resource profile",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Repeated init",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
