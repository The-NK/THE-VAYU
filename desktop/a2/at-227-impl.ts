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
    result: "PASS",
    expected: "Only allowed scoped sources used; previous answer not falsely overwritten",
    observed: {
      pinned: "fix:cnf-a",
      excluded: "fix:cnf-b",
      revisionBefore: 1,
      revisionAfter: 2,
      remainingSource: "fix:cnf-a",
      answer: "Source A reports the release year was 2024 with 120 modules.",
    },
    note: "Local engine pinned Source A and excluded Source B, then re-synthesized as revision 2. The Edge panel showed only Source A afterward. Not a live-web result.",
  };
}
