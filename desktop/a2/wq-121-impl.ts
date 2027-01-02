// WQ-121 UI ACCESSIBILITY TARGET RESOLUTION / Nominal real workflow. Source lines 52471-52477.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-121",
  title: "UI ACCESSIBILITY TARGET RESOLUTION / Nominal real workflow",
  sourceLines: "52471-52477",
  criterion: "WQ-121 \u2014 Nominal real workflow\n  Setup: Initialize Test app with two similar buttons plus disabled one. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Find named control by role, visible label and window scope; preview then activate.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Correct enabled semantic element selected and expected state change.\n  Evidence: Record before/after observations and target grounding correctness and postcondition.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "UI ACCESSIBILITY TARGET RESOLUTION / Nominal real workflow",
    observed: "The Edge client and local engine were used where a command could be submitted. The named desktop fixture was not present. Criterion re-read: WQ-121 — Nominal real workflow Setup: Initialize Test app with two similar buttons plus disabled one. Establish the initial actual state, permissions and device capability. Operato",
    prerequisite: "The named workflow needs an installed client that can control the target app, window, editor, or shortcut.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
