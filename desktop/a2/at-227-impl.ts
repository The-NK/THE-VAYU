// AT-227 User edits source scope. Source lines 60625-60630.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-227",
  title: "User edits source scope",
  sourceLines: "60625-60630",
  criterion: "AT-227: User edits source scope\n  Platform/scope: Research\n  Given: Research session has pinned and excluded test sources\n  When: Change exclusion and re-synthesize\n  Then: Only allowed scoped sources used; previous answer not falsely overwritten\n  Required evidence: Evidence list and revision ID",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "User edits source scope",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
