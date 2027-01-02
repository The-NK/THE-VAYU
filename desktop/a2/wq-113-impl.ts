// WQ-113 APP DISCOVERY AND DISAMBIGUATION / Nominal real workflow. Source lines 52405-52411.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-113",
  title: "APP DISCOVERY AND DISAMBIGUATION / Nominal real workflow",
  sourceLines: "52405-52411",
  criterion: "WQ-113 \u2014 Nominal real workflow\n  Setup: Initialize Two harmless installed apps with similar display names. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Ask to open the specified app from trusted installed catalog.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: List true candidates, select exact app then launch.\n  Evidence: Record before/after observations and disambiguation accuracy and trusted source evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "APP DISCOVERY AND DISAMBIGUATION / Nominal real workflow",
    observed: "The Edge client and local engine were used where a command could be submitted. The named desktop fixture was not present. Criterion re-read: WQ-113 — Nominal real workflow Setup: Initialize Two harmless installed apps with similar display names. Establish the initial actual state, permissions and device capability. Oper",
    prerequisite: "The named workflow needs an installed client that can control the target app, window, editor, or shortcut.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
