// WQ-123 UI ACCESSIBILITY TARGET RESOLUTION / Fault injection and graceful outcome. Source lines 52485-52491.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-123",
  title: "UI ACCESSIBILITY TARGET RESOLUTION / Fault injection and graceful outcome",
  sourceLines: "52485-52491",
  criterion: "WQ-123 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Test app with two similar buttons plus disabled one with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Control moved or hidden after snapshot.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Re-resolve current visible state rather than click stale coordinate.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "UI ACCESSIBILITY TARGET RESOLUTION / Fault injection and graceful outcome",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
