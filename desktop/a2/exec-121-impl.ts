// EXEC-121 English reference. Source lines 62679-62683.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-121",
  title: "English reference",
  sourceLines: "62679-62683",
  criterion: "EXEC-121: English reference\n  Setup and fixture: Short known script with proper nouns\n  Operator or automated action: Decode selected English pack\n  Acceptance / failure boundary: Record WER and correction cases\n  Evidence to retain: Reference comparison",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "English reference",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
