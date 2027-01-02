// WQ-016 TRAY AND FLOATING COMPACT BAR / Independent evidence and comparative metrics. Source lines 51596-51602.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-016",
  title: "TRAY AND FLOATING COMPACT BAR / Independent evidence and comparative metrics",
  sourceLines: "51596-51602",
  criterion: "WQ-016 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Tray and floating compact bar; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Toggle Vayu from tray and keyboard, expand it, switch away and return) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review hotkey latency, window state and focus transitions; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether native orb visible only according to settings; draft and focus preserved. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TRAY AND FLOATING COMPACT BAR / Independent evidence and comparative metrics",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
