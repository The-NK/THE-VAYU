// WQ-056 WAKE-WORD ACTIVATION / Independent evidence and comparative metrics. Source lines 51926-51932.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-056",
  title: "WAKE-WORD ACTIVATION / Independent evidence and comparative metrics",
  sourceLines: "51926-51932",
  criterion: "WQ-056 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Wake-word activation; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Enable Hey Vayu, utter wake phrase then ask to open scratch editor) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review false accept/reject counts and wake-to-panel latency; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether local wake event opens assistant and final phrase becomes scoped intent, not an automatic action from wake alone. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WAKE-WORD ACTIVATION / Independent evidence and comparative metrics",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
