// WQ-417 ANDROID BACKGROUND LIFECYCLE / Nominal real workflow. Source lines 54913-54919.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-417",
  title: "ANDROID BACKGROUND LIFECYCLE / Nominal real workflow",
  sourceLines: "54913-54919",
  criterion: "WQ-417 \u2014 Nominal real workflow\n  Setup: Initialize Physical or emulator fixture with app pause, screen lock and OS kill. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Run a permitted task, background app and restore.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Task state reconciled, no duplicate input or invisible mic.\n  Evidence: Record before/after observations and lifecycle logs and notification privacy.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ANDROID BACKGROUND LIFECYCLE / Nominal real workflow",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
