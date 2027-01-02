// WQ-455 ACCESSIBILITY ANDROID TALKBACK / Regression and fault interaction. Source lines 55219-55225.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-455",
  title: "ACCESSIBILITY ANDROID TALKBACK / Regression and fault interaction",
  sourceLines: "55219-55225",
  criterion: "WQ-455 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Overlay intercepts other app navigation.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains usable labels, order, focus and overlay accessibility. If fault persists, disable problematic mode and fix; keep foreground accessible. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ACCESSIBILITY ANDROID TALKBACK / Regression and fault interaction",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
