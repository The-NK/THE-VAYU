// AT-294 Mixed-language command. Source lines 61401-61406.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-294",
  title: "Mixed-language command",
  sourceLines: "61401-61406",
  criterion: "AT-294: Mixed-language command\n  Platform/scope: English Telugu Hindi and additional supported packs\n  Given: English-Telugu sample with names\n  When: Run selected and automatic language modes\n  Then: Record differences without inventing confidence\n  Required evidence: Comparative outputs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Mixed-language command",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
