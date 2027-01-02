// WQ-211 BROWSER FORM DRAFT / Fault injection and graceful outcome. Source lines 53211-53217.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-211",
  title: "BROWSER FORM DRAFT / Fault injection and graceful outcome",
  sourceLines: "53211-53217",
  criterion: "WQ-211 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Test form with ordinary synthetic fields and submit button with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Target form changes labels or required fields.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Re-inspect and request missing user decision.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "BROWSER FORM DRAFT / Fault injection and graceful outcome",
    observed: "The local engine fetched https://docs.python.org/3/ and returned the page title, but no client tab was opened or cancelled. Criterion re-read: WQ-211 — Fault injection and graceful outcome Setup: Prepare Test form with ordinary synthetic fields and submit button with state snapshot and isolate the failure using a disposab",
    prerequisite: "A controlled browser tab or test form that the client can navigate or fill is required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
