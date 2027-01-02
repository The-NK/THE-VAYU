// WQ-024 DESKTOP TOPMOST AND FOCUS / Independent evidence and comparative metrics. Source lines 51662-51668.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-024",
  title: "DESKTOP TOPMOST AND FOCUS / Independent evidence and comparative metrics",
  sourceLines: "51662-51668",
  criterion: "WQ-024 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Desktop topmost and focus; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Pin Vayu then unpin and focus chosen editor) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review observed foreground window identity and interaction latency; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether topmost toggles correctly; editor focus follows deliberate selection. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DESKTOP TOPMOST AND FOCUS / Independent evidence and comparative metrics",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
