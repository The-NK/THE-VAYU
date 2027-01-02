// EXEC-098 License review. Source lines 62544-62548.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-098",
  title: "License review",
  sourceLines: "62544-62548",
  criterion: "EXEC-098: License review\n  Setup and fixture: Pinned code models and VAD\n  Operator or automated action: Inspect notices\n  Acceptance / failure boundary: Distribution terms documented and included\n  Evidence to retain: Notice files",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "License review",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
