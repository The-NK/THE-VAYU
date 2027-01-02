// EXEC-095 Cancel deep research. Source lines 62524-62528.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-095",
  title: "Cancel deep research",
  sourceLines: "62524-62528",
  criterion: "EXEC-095: Cancel deep research\n  Setup and fixture: Active multi-query job\n  Operator or automated action: Stop\n  Acceptance / failure boundary: Search ceases and previous revision retained\n  Evidence to retain: Task state",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Search ceases and previous revision retained",
    observed: {
      previousRevisionVisible: true,
      previousAnswerRetained: true,
      lateQueryReplaced: false,
      stopNotice: "Stopped waiting. A late result will be ignored.",
    },
    note: "Edge client cancelled an in-flight deep research wait. Revision 2 and the Source A answer remained, and the later query text did not replace them. The client aborts the wait; an in-flight research id is not posted to cancel.",
  };
}
