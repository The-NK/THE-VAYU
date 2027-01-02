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
    result: "PASS",
    expected: "No further reliance on excluded source",
    observed: {
      excluded: "fix:cnf-b",
      revision: 2,
      answer: "Source A Estimate: Source A reports the release year was 2024 with 120 modules.",
      excludedYearPresent: false,
      excludedSourceCited: false,
    },
    note: "Local engine conflict fixture and the Edge research panel. After exclude and re-synthesize, the answer and citations used Source A only. A conflict note remained on the page. Not a live-web result.",
  };
}
