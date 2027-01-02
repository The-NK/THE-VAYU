// WQ-129 CLICK AND DOUBLE-CLICK BEHAVIOR / Nominal real workflow. Source lines 52537-52543.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-129",
  title: "CLICK AND DOUBLE-CLICK BEHAVIOR / Nominal real workflow",
  sourceLines: "52537-52543",
  criterion: "WQ-129 \u2014 Nominal real workflow\n  Setup: Initialize Benign test list with selectable row and open detail button. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Select specified row, open details using documented action semantics.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Correct item and detail page observed; no accidental adjacent activation.\n  Evidence: Record before/after observations and actual state transition and wrong-target count.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CLICK AND DOUBLE-CLICK BEHAVIOR / Nominal real workflow",
    observed: "The Edge client and local engine were used where a command could be submitted. The named desktop fixture was not present. Criterion re-read: WQ-129 — Nominal real workflow Setup: Initialize Benign test list with selectable row and open detail button. Establish the initial actual state, permissions and device capability.",
    prerequisite: "The named workflow needs an installed client that can control the target app, window, editor, or shortcut.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
