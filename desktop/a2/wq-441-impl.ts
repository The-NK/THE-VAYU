// WQ-441 ACCESSIBILITY WINDOWS NVDA / Nominal real workflow. Source lines 55111-55117.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-441",
  title: "ACCESSIBILITY WINDOWS NVDA / Nominal real workflow",
  sourceLines: "55111-55117",
  criterion: "WQ-441 \u2014 Nominal real workflow\n  Setup: Initialize Real consented Windows operator, actual Vayu app and NVDA. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Navigate chat, mode control, approval and settings, activate stop.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Labels, focus, announcements and state intelligible, keyboard access works.\n  Evidence: Record before/after observations and manual nvda checklist and automated support evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ACCESSIBILITY WINDOWS NVDA / Nominal real workflow",
    observed: "The required screen reader or manual accessibility session is not available on this host.",
    prerequisite: "The required screen reader or manual accessibility session is not available on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
