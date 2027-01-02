// EXEC-136 Invalid model. Source lines 62764-62768.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-136",
  title: "Invalid model",
  sourceLines: "62764-62768",
  criterion: "EXEC-136: Invalid model\n  Setup and fixture: Malformed fixture activation\n  Operator or automated action: Initialize native decoder\n  Acceptance / failure boundary: Bounded error returned safely\n  Evidence to retain: FFI test",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Invalid model",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
