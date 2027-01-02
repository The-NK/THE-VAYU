// WQ-404 ANDROID PAIRING AND HTTPS TRUST / Policy boundary and unauthorized variant. Source lines 54802-54808.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-404",
  title: "ANDROID PAIRING AND HTTPS TRUST / Policy boundary and unauthorized variant",
  sourceLines: "54802-54808",
  criterion: "WQ-404 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Physical or emulator Android, approved staging engine URL and test identity.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Attempt replay pairing challenge or guess secret.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Reject and rate-limit. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ANDROID PAIRING AND HTTPS TRUST / Policy boundary and unauthorized variant",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
