// WQ-107 OFFLINE DETERMINISTIC APP LAUNCH / Fault injection and graceful outcome. Source lines 52353-52359.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-107",
  title: "OFFLINE DETERMINISTIC APP LAUNCH / Fault injection and graceful outcome",
  sourceLines: "52353-52359",
  criterion: "WQ-107 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Windows approved installed editor; network isolated; local provider selected with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Requested app not installed.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Honest unavailable state with safe alternatives.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "OFFLINE DETERMINISTIC APP LAUNCH / Fault injection and graceful outcome",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
