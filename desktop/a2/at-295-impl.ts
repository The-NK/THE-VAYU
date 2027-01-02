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
    expected: "Ambiguous financial term",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
