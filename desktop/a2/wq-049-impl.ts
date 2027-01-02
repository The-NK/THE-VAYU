// WQ-049 WAKE-WORD ACTIVATION / Nominal real workflow. Source lines 51877-51883.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-049",
  title: "WAKE-WORD ACTIVATION / Nominal real workflow",
  sourceLines: "51877-51883",
  criterion: "WQ-049 \u2014 Nominal real workflow\n  Setup: Initialize Local installed wake detector with authorized audio samples, network disabled. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Enable Hey Vayu, utter wake phrase then ask to open scratch editor.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Local wake event opens assistant and final phrase becomes scoped intent, not an automatic action from wake alone.\n  Evidence: Record before/after observations and false accept/reject counts and wake-to-panel latency.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WAKE-WORD ACTIVATION / Nominal real workflow",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
