// EXEC-186 Offline device. Source lines 63054-63058.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-186",
  title: "Offline device",
  sourceLines: "63054-63058",
  criterion: "EXEC-186: Offline device\n  Setup and fixture: Paired device disconnected then revoked\n  Operator or automated action: Reconnect\n  Acceptance / failure boundary: Revocation enforced on next contact\n  Evidence to retain: Connection record",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Offline device",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
