// WQ-091 SPEECH DUPLEX, TURN TAKING AND BARGE-IN / Fault injection and graceful outcome. Source lines 52221-52227.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-091",
  title: "SPEECH DUPLEX, TURN TAKING AND BARGE-IN / Fault injection and graceful outcome",
  sourceLines: "52221-52227",
  criterion: "WQ-091 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Approved synthetic speech response and mic/headset; playback controls with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Bluetooth device vanishes while speaking.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Switch only after clear device selection or use text fallback.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "SPEECH DUPLEX, TURN TAKING AND BARGE-IN / Fault injection and graceful outcome",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
