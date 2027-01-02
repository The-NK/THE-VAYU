// WQ-435 ANDROID PACKAGING AND DEBUG APK / Fault injection and graceful outcome. Source lines 55059-55065.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-435",
  title: "ANDROID PACKAGING AND DEBUG APK / Fault injection and graceful outcome",
  sourceLines: "55059-55065",
  criterion: "WQ-435 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Approved Android device with debug installation path, checksum verified with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Device architecture or SDK unsupported.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Do not claim install; explain required target.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ANDROID PACKAGING AND DEBUG APK / Fault injection and graceful outcome",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
