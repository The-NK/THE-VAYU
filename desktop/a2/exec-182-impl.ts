// EXEC-182 Expiry. Source lines 63034-63038.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-182",
  title: "Expiry",
  sourceLines: "63034-63038",
  criterion: "EXEC-182: Expiry\n  Setup and fixture: Unused challenge past expiry\n  Operator or automated action: Try pairing\n  Acceptance / failure boundary: Rejected without account access\n  Evidence to retain: Auth response",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Expiry",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
