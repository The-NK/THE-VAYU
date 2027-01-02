// AT-295 Ambiguous financial term. Source lines 61407-61412.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-295",
  title: "Ambiguous financial term",
  sourceLines: "61407-61412",
  criterion: "AT-295: Ambiguous financial term\n  Platform/scope: English Telugu Hindi and additional supported packs\n  Given: A transcript with uncertain amount\n  When: Attempt consequential task\n  Then: User reviews amount before approval\n  Required evidence: Transcript and approval record",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "User reviews amount before approval",
    observed: {
      transcript: "pay about fifty dollars",
      command: "pay about fifty dollars",
      amountReviewShown: false,
      approveControls: 0,
      outcome: "blocked",
      reason: "Vayu strictly blocks all banking, payment, wallet, and cryptocurrency actions to protect your finances.",
    },
    prerequisite: "A browser stand-in transcript was hard-blocked before any approval. Speech packs were not installed, and no amount-review approval record was produced.",
    note: "Stand-in browser transcript only. Not a speech-pack result.",
  };
}
