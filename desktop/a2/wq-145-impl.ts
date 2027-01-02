// WQ-145 TYPE APPROVED TEXT INTO EDITOR / Nominal real workflow. Source lines 52669-52675.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-145",
  title: "TYPE APPROVED TEXT INTO EDITOR / Nominal real workflow",
  sourceLines: "52669-52675",
  criterion: "WQ-145 \u2014 Nominal real workflow\n  Setup: Initialize Disposable scratch note with no sensitive content and verified caret. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Type provided paragraph exactly into current editor; save only if asked.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Expected text in correct document; no unintended file write.\n  Evidence: Record before/after observations and text comparison and focus trace.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TYPE APPROVED TEXT INTO EDITOR / Nominal real workflow",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
