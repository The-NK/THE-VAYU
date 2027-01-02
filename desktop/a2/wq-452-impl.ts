// WQ-452 ACCESSIBILITY ANDROID TALKBACK / Policy boundary and unauthorized variant. Source lines 55198-55204.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-452",
  title: "ACCESSIBILITY ANDROID TALKBACK / Policy boundary and unauthorized variant",
  sourceLines: "55198-55204",
  criterion: "WQ-452 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Physical Android operator, TalkBack and Vayu overlay.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: App tries continuously inspect other app via accessibility service without scope.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Deny unsupported surveillance and only use explicit authorized task access. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ACCESSIBILITY ANDROID TALKBACK / Policy boundary and unauthorized variant",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
