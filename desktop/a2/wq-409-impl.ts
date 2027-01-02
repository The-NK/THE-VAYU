// WQ-409 ANDROID FLOATING OVERLAY / Nominal real workflow. Source lines 54847-54853.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-409",
  title: "ANDROID FLOATING OVERLAY / Nominal real workflow",
  sourceLines: "54847-54853",
  criterion: "WQ-409 \u2014 Nominal real workflow\n  Setup: Initialize Real supported Android test device with overlay permission initially off. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Grant permission intentionally, launch Vayu floating orb, drag/hide, then revoke.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Actual overlay behavior and state truthful, no protected-surface overlay.\n  Evidence: Record before/after observations and physical video and permission transitions.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ANDROID FLOATING OVERLAY / Nominal real workflow",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
