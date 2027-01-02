// AT-323 Pairing replay. Source lines 61575-61580.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-323",
  title: "Pairing replay",
  sourceLines: "61575-61580",
  criterion: "AT-323: Pairing replay\n  Platform/scope: Desktop Android and backend\n  Given: Consumed pairing challenge\n  When: Submit it again from another device\n  Then: Rejected without session creation\n  Required evidence: API test",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Pairing replay",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
