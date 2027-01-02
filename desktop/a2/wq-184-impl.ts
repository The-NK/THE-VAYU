// WQ-184 WINDOW WORKSPACE PRESET / Independent evidence and comparative metrics. Source lines 52982-52988.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-184",
  title: "WINDOW WORKSPACE PRESET / Independent evidence and comparative metrics",
  sourceLines: "52982-52988",
  criterion: "WQ-184 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Window workspace preset; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Preview preset; open or arrange only approved listed apps) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review plan/results diff and unchanged unrelated windows; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether all permitted apps arranged, no surprise launch or closure. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOW WORKSPACE PRESET / Independent evidence and comparative metrics",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
