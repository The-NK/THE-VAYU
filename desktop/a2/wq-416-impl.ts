// WQ-416 ANDROID FLOATING OVERLAY / Independent evidence and comparative metrics. Source lines 54896-54902.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-416",
  title: "ANDROID FLOATING OVERLAY / Independent evidence and comparative metrics",
  sourceLines: "54896-54902",
  criterion: "WQ-416 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Android floating overlay; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Grant permission intentionally, launch Vayu floating orb, drag/hide, then revoke) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review physical video and permission transitions; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether actual overlay behavior and state truthful, no protected-surface overlay. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ANDROID FLOATING OVERLAY / Independent evidence and comparative metrics",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
