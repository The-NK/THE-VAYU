// EXEC-131 Delete recording. Source lines 62734-62738.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-131",
  title: "Delete recording",
  sourceLines: "62734-62738",
  criterion: "EXEC-131: Delete recording\n  Setup and fixture: Synthetic retained local audio file\n  Operator or automated action: Request deletion\n  Acceptance / failure boundary: File removed within authorized scope; transcript policy respected\n  Evidence to retain: Filesystem check",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Delete recording",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
