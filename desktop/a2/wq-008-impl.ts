// WQ-008 NATIVE LAUNCH AND VERSION HANDSHAKE / Independent evidence and comparative metrics. Source lines 51530-51536.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-008",
  title: "NATIVE LAUNCH AND VERSION HANDSHAKE / Independent evidence and comparative metrics",
  sourceLines: "51530-51536",
  criterion: "WQ-008 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Native launch and version handshake; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Launch Vayu from Start menu, pair to isolated test backend and open settings) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review cold startup, handshake latency and fail-closed result; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether actual native process starts; compatible engine status appears; correct account selected. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "NATIVE LAUNCH AND VERSION HANDSHAKE / Independent evidence and comparative metrics",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
