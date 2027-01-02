// EXEC-111 Silence. Source lines 62619-62623.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-111",
  title: "Silence",
  sourceLines: "62619-62623",
  criterion: "EXEC-111: Silence\n  Setup and fixture: Room or synthetic zero input\n  Operator or automated action: Start and wait idle timeout\n  Acceptance / failure boundary: No fabricated words\n  Evidence to retain: Session log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Silence",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
