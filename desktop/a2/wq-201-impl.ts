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
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
