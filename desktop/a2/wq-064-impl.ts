// WQ-064 SPEECH SAMPLING AND FORMAT / Independent evidence and comparative metrics. Source lines 51992-51998.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-064",
  title: "SPEECH SAMPLING AND FORMAT / Independent evidence and comparative metrics",
  sourceLines: "51992-51998",
  criterion: "WQ-064 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Speech sampling and format; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Run local transcription with exact expected test phrases) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review wer, command-intent accuracy and asr latency by language; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether valid PCM conversion and appropriate language selection; actual transcript and metrics recorded. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "SPEECH SAMPLING AND FORMAT / Independent evidence and comparative metrics",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
