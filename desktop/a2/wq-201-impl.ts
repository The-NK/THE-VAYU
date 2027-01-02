// WQ-201 BROWSER LOCAL NAVIGATION / Nominal real workflow. Source lines 53131-53137.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-201",
  title: "BROWSER LOCAL NAVIGATION / Nominal real workflow",
  sourceLines: "53131-53137",
  criterion: "WQ-201 \u2014 Nominal real workflow\n  Setup: Initialize Allowed ordinary web tab with known HTTPS test URL. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Open page requested by user and show relevant section.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Expected origin and content observed; no secret egress.\n  Evidence: Record before/after observations and url and tab identity, redirects checked.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "BROWSER LOCAL NAVIGATION / Nominal real workflow",
    observed: "The local engine fetched https://docs.python.org/3/ and returned the page title, but no client tab was opened or cancelled. Criterion re-read: WQ-201 — Nominal real workflow Setup: Initialize Allowed ordinary web tab with known HTTPS test URL. Establish the initial actual state, permissions and device capability. Operator",
    prerequisite: "A controlled browser tab or test form that the client can navigate or fill is required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
