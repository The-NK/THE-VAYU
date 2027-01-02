// WQ-467 REDUCED MOTION AND VISUAL PREFERENCES / Fault injection and graceful outcome. Source lines 55323-55329.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-467",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Fault injection and graceful outcome",
  sourceLines: "55323-55329",
  criterion: "WQ-467 \u2014 Fault injection and graceful outcome\n  Setup: Prepare OS reduced-motion and app preference combinations, dark/light and high contrast with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: System setting changes while app active.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Preference updates without losing user context.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "REDUCED MOTION AND VISUAL PREFERENCES / Fault injection and graceful outcome",
    observed: "The reduced-motion criterion needs OS reduced-motion, app preference, dark/light and high-contrast combinations. The full combination matrix was not completed on this host.",
    prerequisite: "The reduced-motion criterion needs OS reduced-motion, app preference, dark/light and high-contrast combinations. The full combination matrix was not completed on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
