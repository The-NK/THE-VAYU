// WQ-398 CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Resume and durable state validation. Source lines 54750-54756.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-398",
  title: "CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Resume and durable state validation",
  sourceLines: "54750-54756",
  criterion: "WQ-398 \u2014 Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Disconnect after plan prior to execute.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: Require valid device/session and current target before resume.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Resume and durable state validation",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
