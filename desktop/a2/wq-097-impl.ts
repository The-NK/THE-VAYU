// WQ-097 AUDIO DEVICES AND RESOURCE LIFETIME / Nominal real workflow. Source lines 52273-52279.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-097",
  title: "AUDIO DEVICES AND RESOURCE LIFETIME / Nominal real workflow",
  sourceLines: "52273-52279",
  criterion: "WQ-097 \u2014 Nominal real workflow\n  Setup: Initialize Windows built-in and external mic; Android consented hardware test. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Switch input and output then disconnect selected device.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Correct selected device, actionable failure state and no phantom recording.\n  Evidence: Record before/after observations and device identifier redaction, cpu and release latency.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "AUDIO DEVICES AND RESOURCE LIFETIME / Nominal real workflow",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
