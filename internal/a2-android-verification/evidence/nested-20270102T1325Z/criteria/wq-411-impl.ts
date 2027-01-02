// WQ-411 ANDROID FLOATING OVERLAY / Fault injection and graceful outcome. Source lines 54861-54867.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-411",
  title: "ANDROID FLOATING OVERLAY / Fault injection and graceful outcome",
  sourceLines: "54861-54867",
  criterion: "WQ-411 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Real supported Android test device with overlay permission initially off with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: OS denies overlay or restricts background service.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Normal foreground app remains usable; clear instructions.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ANDROID FLOATING OVERLAY / Fault injection and graceful outcome",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
