// EXEC-120 Long dictation. Source lines 62669-62673.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-120",
  title: "Long dictation",
  sourceLines: "62669-62673",
  criterion: "EXEC-120: Long dictation\n  Setup and fixture: Consented multi-minute recording\n  Operator or automated action: Transcribe chunks\n  Acceptance / failure boundary: No dropped or duplicated boundary words beyond measured accuracy\n  Evidence to retain: Alignment score",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Long dictation",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
