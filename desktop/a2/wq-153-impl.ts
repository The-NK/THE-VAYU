// WQ-153 KEYBOARD SHORTCUTS AND NAVIGATION / Nominal real workflow. Source lines 52735-52741.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-153",
  title: "KEYBOARD SHORTCUTS AND NAVIGATION / Nominal real workflow",
  sourceLines: "52735-52741",
  criterion: "WQ-153 \u2014 Nominal real workflow\n  Setup: Initialize Ordinary app with documented safe shortcut tests. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Navigate to next tab or invoke user-requested copy in selected app.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Expected current tab/selection without accidental global shortcut.\n  Evidence: Record before/after observations and shortcut outcome and no unrelated state change.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "KEYBOARD SHORTCUTS AND NAVIGATION / Nominal real workflow",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
