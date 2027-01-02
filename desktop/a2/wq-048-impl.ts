// WQ-048 ALWAYS-VISIBLE MICROPHONE STATE / Independent evidence and comparative metrics. Source lines 51860-51866.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-048",
  title: "ALWAYS-VISIBLE MICROPHONE STATE / Independent evidence and comparative metrics",
  sourceLines: "51860-51866",
  criterion: "WQ-048 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Always-visible microphone state; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Enable push-to-talk, record synthetic phrase, stop and mute) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review capture indicator correctness and close timing; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether visible indicator matches OS capture; no raw audio retention by default. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ALWAYS-VISIBLE MICROPHONE STATE / Independent evidence and comparative metrics",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
