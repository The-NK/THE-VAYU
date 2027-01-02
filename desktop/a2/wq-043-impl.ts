// WQ-043 ALWAYS-VISIBLE MICROPHONE STATE / Fault injection and graceful outcome. Source lines 51825-51831.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-043",
  title: "ALWAYS-VISIBLE MICROPHONE STATE / Fault injection and graceful outcome",
  sourceLines: "51825-51831",
  criterion: "WQ-043 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Consented test mic and text chat; default recording disabled with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Permission revoked mid-capture.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Release device and expose clear fallback.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ALWAYS-VISIBLE MICROPHONE STATE / Fault injection and graceful outcome",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
