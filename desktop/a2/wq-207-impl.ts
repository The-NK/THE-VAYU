// WQ-207 BROWSER LOCAL NAVIGATION / Regression and fault interaction. Source lines 53173-53179.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-207",
  title: "BROWSER LOCAL NAVIGATION / Regression and fault interaction",
  sourceLines: "53173-53179",
  criterion: "WQ-207 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Redirect to unexpected host or login wall.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains expected origin and content observed; no secret egress. If fault persists, pause, show destination or require user sign-in. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "BROWSER LOCAL NAVIGATION / Regression and fault interaction",
    observed: "The local engine fetched https://docs.python.org/3/ and returned the page title, but no client tab was opened or cancelled. Criterion re-read: WQ-207 — Regression and fault interaction Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Redirect to unexpected host or login wall. Oper",
    prerequisite: "A controlled browser tab or test form that the client can navigate or fill is required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
