// WQ-209 BROWSER FORM DRAFT / Nominal real workflow. Source lines 53197-53203.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-209",
  title: "BROWSER FORM DRAFT / Nominal real workflow",
  sourceLines: "53197-53203",
  criterion: "WQ-209 \u2014 Nominal real workflow\n  Setup: Initialize Test form with ordinary synthetic fields and submit button. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Fill user-specified values and preview without submission.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Correct fields and destination; no external write.\n  Evidence: Record before/after observations and field diff and no network submission.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "BROWSER FORM DRAFT / Nominal real workflow",
    observed: "The local engine fetched https://docs.python.org/3/ and returned the page title, but no client tab was opened or cancelled. Criterion re-read: WQ-209 — Nominal real workflow Setup: Initialize Test form with ordinary synthetic fields and submit button. Establish the initial actual state, permissions and device capability. ",
    prerequisite: "A controlled browser tab or test form that the client can navigate or fill is required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
