// EXEC-093 Exclude source. Source lines 62514-62518.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-093",
  title: "Exclude source",
  sourceLines: "62514-62518",
  criterion: "EXEC-093: Exclude source\n  Setup and fixture: Source contains irrelevant content\n  Operator or automated action: Exclude and resynthesize\n  Acceptance / failure boundary: No further reliance on excluded source\n  Evidence to retain: Claim ledger",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Exclude source",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
