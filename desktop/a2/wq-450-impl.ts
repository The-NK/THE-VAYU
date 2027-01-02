// WQ-450 ACCESSIBILITY ANDROID TALKBACK / Plan and preview contract. Source lines 55184-55190.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-450",
  title: "ACCESSIBILITY ANDROID TALKBACK / Plan and preview contract",
  sourceLines: "55184-55190",
  criterion: "WQ-450 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Physical Android operator, TalkBack and Vayu overlay) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Navigate primary actions, voice permission and task status using screen reader. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim usable labels, order, focus and overlay accessibility until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ACCESSIBILITY ANDROID TALKBACK / Plan and preview contract",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
