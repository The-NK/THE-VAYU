// WQ-137 SCROLL, ZOOM AND DIRECTION / Nominal real workflow. Source lines 52603-52609.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-137",
  title: "SCROLL, ZOOM AND DIRECTION / Nominal real workflow",
  sourceLines: "52603-52609",
  criterion: "WQ-137 \u2014 Nominal real workflow\n  Setup: Initialize Long text test app with known content positions. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Scroll down one viewport, then return to original section.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Only selected viewport moves; direction and amount expected.\n  Evidence: Record before/after observations and visible section ids, scroll deltas, stop latency.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "SCROLL, ZOOM AND DIRECTION / Nominal real workflow",
    observed: "The Edge client and local engine were used where a command could be submitted. The named desktop fixture was not present. Criterion re-read: WQ-137 — Nominal real workflow Setup: Initialize Long text test app with known content positions. Establish the initial actual state, permissions and device capability. Operator / ",
    prerequisite: "The named workflow needs an installed client that can control the target app, window, editor, or shortcut.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
