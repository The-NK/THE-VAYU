// AT-384 Physical evidence. Source lines 61941-61946.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-384",
  title: "Physical evidence",
  sourceLines: "61941-61946",
  criterion: "AT-384: Physical evidence\n  Platform/scope: All five requirement tracks\n  Given: Native CI passes but hardware untested\n  When: Compute release status\n  Then: Physical gate remains blocked\n  Required evidence: Traceability report",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Physical evidence",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
