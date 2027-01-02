// WQ-200 VISUAL GROUNDING FALLBACKS / Independent evidence and comparative metrics. Source lines 53114-53120.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-200",
  title: "VISUAL GROUNDING FALLBACKS / Independent evidence and comparative metrics",
  sourceLines: "53114-53120",
  criterion: "WQ-200 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Visual grounding fallbacks; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Locate requested visible control in image and revalidate before permitted action) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review wrong-target avoidance and screenshot egress evidence; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether target confidently verified or ask clarification; no arbitrary coordinate guessing. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "VISUAL GROUNDING FALLBACKS / Independent evidence and comparative metrics",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
