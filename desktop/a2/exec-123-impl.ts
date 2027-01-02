// EXEC-123 Hindi reference. Source lines 62689-62693.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-123",
  title: "Hindi reference",
  sourceLines: "62689-62693",
  criterion: "EXEC-123: Hindi reference\n  Setup and fixture: Hindi utterance with numeric phrase\n  Operator or automated action: Decode and compare\n  Acceptance / failure boundary: Record measured errors and preserve review\n  Evidence to retain: Evaluation table",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Hindi reference",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
