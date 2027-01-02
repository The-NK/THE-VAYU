// WQ-451 ACCESSIBILITY ANDROID TALKBACK / Fault injection and graceful outcome. Source lines 55191-55197.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-451",
  title: "ACCESSIBILITY ANDROID TALKBACK / Fault injection and graceful outcome",
  sourceLines: "55191-55197",
  criterion: "WQ-451 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Physical Android operator, TalkBack and Vayu overlay with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Overlay intercepts other app navigation.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Disable problematic mode and fix; keep foreground accessible.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ACCESSIBILITY ANDROID TALKBACK / Fault injection and graceful outcome",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
