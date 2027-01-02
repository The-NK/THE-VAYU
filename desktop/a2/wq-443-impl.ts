// WQ-443 ACCESSIBILITY WINDOWS NVDA / Fault injection and graceful outcome. Source lines 55125-55131.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-443",
  title: "ACCESSIBILITY WINDOWS NVDA / Fault injection and graceful outcome",
  sourceLines: "55125-55131",
  criterion: "WQ-443 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Real consented Windows operator, actual Vayu app and NVDA with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Modal traps focus or dynamic state unannounced.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Mark defect and fix native/DOM semantics.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ACCESSIBILITY WINDOWS NVDA / Fault injection and graceful outcome",
    observed: "The required screen reader or manual accessibility session is not available on this host.",
    prerequisite: "The required screen reader or manual accessibility session is not available on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
