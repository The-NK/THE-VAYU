// AT-043 Monitor removal. Source lines 58680-58685.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-043",
  title: "Monitor removal",
  sourceLines: "58680-58685",
  criterion: "AT-043: Monitor removal\n  Platform/scope: Windows\n  Given: Orb on secondary monitor\n  When: Disconnect monitor or simulate new layout\n  Then: Orb relocates within visible work area\n  Required evidence: Display-change event and bounds assert",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Monitor removal",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
