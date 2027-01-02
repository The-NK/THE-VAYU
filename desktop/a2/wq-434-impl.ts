// WQ-434 ANDROID PACKAGING AND DEBUG APK / Plan and preview contract. Source lines 55052-55058.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-434",
  title: "ANDROID PACKAGING AND DEBUG APK / Plan and preview contract",
  sourceLines: "55052-55058",
  criterion: "WQ-434 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Approved Android device with debug installation path, checksum verified) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Install test APK then candidate upgrade and normal uninstall. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim version, compatibility and secure data migration verified until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ANDROID PACKAGING AND DEBUG APK / Plan and preview contract",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
