// WQ-410 ANDROID FLOATING OVERLAY / Plan and preview contract. Source lines 54854-54860.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-410",
  title: "ANDROID FLOATING OVERLAY / Plan and preview contract",
  sourceLines: "54854-54860",
  criterion: "WQ-410 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Real supported Android test device with overlay permission initially off) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Grant permission intentionally, launch Vayu floating orb, drag/hide, then revoke. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim actual overlay behavior and state truthful, no protected-surface overlay until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ANDROID FLOATING OVERLAY / Plan and preview contract",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
