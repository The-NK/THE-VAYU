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
    result: "FAILED",
    expected: "Linked evidence visible, conversation scroll retained",
    observed: {
      researchId: "res_d5bff0afb0",
      sourceIds: ["fix:cnf-a", "fix:cnf-b"],
      drawerHidden: true,
      drawerShownAgain: true,
      answerStillVisible: true,
      scrollBeforeHide: 240,
      scrollAfterReturn: 1259,
    },
    note: "Edge client with a local-engine conflict fixture. The evidence drawer hid and reopened, and the answer stayed visible. Page scroll moved from 240 to 1259. Not a native result.",
  };
}
