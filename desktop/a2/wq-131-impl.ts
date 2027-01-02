// WQ-131 CLICK AND DOUBLE-CLICK BEHAVIOR / Fault injection and graceful outcome. Source lines 52551-52557.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-131",
  title: "CLICK AND DOUBLE-CLICK BEHAVIOR / Fault injection and graceful outcome",
  sourceLines: "52551-52557",
  criterion: "WQ-131 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Benign test list with selectable row and open detail button with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Window layout changed after resize.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Re-select based on role/identity, not guessed pixel.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CLICK AND DOUBLE-CLICK BEHAVIOR / Fault injection and graceful outcome",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
