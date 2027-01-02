// WQ-397 CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Stop, cancellation and safe pause. Source lines 54743-54749.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-397",
  title: "CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Stop, cancellation and safe pause",
  sourceLines: "54743-54749",
  criterion: "WQ-397 \u2014 Stop, cancellation and safe pause\n  Setup: Open the workflow (Cross-device Android-to-Windows task) with permitted scope and make its stop control observable.\n  Operator / test action: Perform the allowed workflow up to this boundary: Disconnect after plan prior to execute. Then use the relevant cancellation/stop control.\n  Observable check: Inspect which operations actually completed, which were pending, and whether future side effects stopped.\n  Acceptance boundary: No pending unauthorized action executes after stop. If already-completed effects exist, report them accurately; follow existing scoped recovery protocol.\n  Evidence: Record cancellation event, last completed operation, pending stage, recovery choices and measured timing where feasible.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CROSS-DEVICE ANDROID-TO-WINDOWS TASK / Stop, cancellation and safe pause",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
