// WQ-161 FOCUS, CLOSE AND UNSAVED CHANGES / Nominal real workflow. Source lines 52801-52807.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-161",
  title: "FOCUS, CLOSE AND UNSAVED CHANGES / Nominal real workflow",
  sourceLines: "52801-52807",
  criterion: "WQ-161 \u2014 Nominal real workflow\n  Setup: Initialize Two scratch editor windows, one with unsaved text. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Switch to requested window and close it only after resolving unsaved prompt.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Correct window targeted; existing app confirmation respected.\n  Evidence: Record before/after observations and window state, contents and decision receipt.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "FOCUS, CLOSE AND UNSAVED CHANGES / Nominal real workflow",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
