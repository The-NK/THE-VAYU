// WQ-400 CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Independent evidence and comparative metrics. Source lines 54764-54770.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-400",
  title: "CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Independent evidence and comparative metrics",
  sourceLines: "54764-54770",
  criterion: "WQ-400 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Cross-device Android-to-Windows task; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Request from Android to open editor on selected Windows device) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review device ids redacted, receipt and actual windows state; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether owner sees correct target, authorization enforced, Windows action result returns. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Independent evidence and comparative metrics",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
