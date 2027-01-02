// WQ-099 AUDIO DEVICES AND RESOURCE LIFETIME / Fault injection and graceful outcome. Source lines 52287-52293.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-099",
  title: "AUDIO DEVICES AND RESOURCE LIFETIME / Fault injection and graceful outcome",
  sourceLines: "52287-52293",
  criterion: "WQ-099 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Windows built-in and external mic; Android consented hardware test with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: OS microphone permission denied.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Graceful text-only session.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "AUDIO DEVICES AND RESOURCE LIFETIME / Fault injection and graceful outcome",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
