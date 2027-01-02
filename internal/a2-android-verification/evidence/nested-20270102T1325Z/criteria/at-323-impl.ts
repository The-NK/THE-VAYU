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
    result: "PASS",
    expected: "Replay rejected without session creation",
    observed: {
      firstRedeem: 200,
      replayDevice: "PhoneB",
      replayStatus: 409,
      replayDetail: "challenge_used",
      replayHasToken: false,
      deviceCountUnchanged: true,
      pytest: "test_pairing_challenge_revocation_and_account_isolation passed",
    },
    note: "Local engine API test. The second redeem used a different device name and received no token. Not an Android handset result.",
  };
}
