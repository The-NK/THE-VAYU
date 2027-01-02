// EXEC-101 Untrusted binary. Source lines 62559-62563.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-101",
  title: "Untrusted binary",
  sourceLines: "62559-62563",
  criterion: "EXEC-101: Untrusted binary\n  Setup and fixture: Third-party replacement offered\n  Operator or automated action: Install through manager\n  Acceptance / failure boundary: Rejected unless approved and verified\n  Evidence to retain: Source validation",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Untrusted binary",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
