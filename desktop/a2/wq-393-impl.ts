// WQ-393 CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Nominal real workflow. Source lines 54715-54721.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-393",
  title: "CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Nominal real workflow",
  sourceLines: "54715-54721",
  criterion: "WQ-393 \u2014 Nominal real workflow\n  Setup: Initialize Approved paired Android and Windows test clients; permitted scratch editor. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Request from Android to open editor on selected Windows device.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Owner sees correct target, authorization enforced, Windows action result returns.\n  Evidence: Record before/after observations and device ids redacted, receipt and actual windows state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Nominal real workflow",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
