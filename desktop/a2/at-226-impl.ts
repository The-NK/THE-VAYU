// AT-226 Source drawer navigation. Source lines 60619-60624.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-226",
  title: "Source drawer navigation",
  sourceLines: "60619-60624",
  criterion: "AT-226: Source drawer navigation\n  Platform/scope: Research UI\n  Given: Answer contains verified source references\n  When: Open source drawer and return to answer\n  Then: Linked evidence visible, conversation scroll retained\n  Required evidence: Interaction trace and source IDs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Source drawer navigation",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
