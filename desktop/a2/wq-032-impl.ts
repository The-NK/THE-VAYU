// WQ-032 MULTI-MONITOR DRAG AND DPI SCALING / Independent evidence and comparative metrics. Source lines 51728-51734.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-032",
  title: "MULTI-MONITOR DRAG AND DPI SCALING / Independent evidence and comparative metrics",
  sourceLines: "51728-51734",
  criterion: "WQ-032 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Multi-monitor drag and DPI scaling; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Drag compact orb across monitor edges, expand, move monitor and restore) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review monitor coordinates, dpi and actual window bounds; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether orb stays reachable within display work areas with correctly transformed hit targets. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "MULTI-MONITOR DRAG AND DPI SCALING / Independent evidence and comparative metrics",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
