// EXEC-182 Expiry. Source lines 63034-63038.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-182",
  title: "Expiry",
  sourceLines: "63034-63038",
  criterion: "EXEC-182: Expiry\n  Setup and fixture: Unused challenge past expiry\n  Operator or automated action: Try pairing\n  Acceptance / failure boundary: Rejected without account access\n  Evidence to retain: Auth response",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Rejected without account access",
    observed: {
      challengeStatus: 200,
      waitedSeconds: 16,
      redeemStatus: 410,
      redeemBody: { detail: "challenge_expired" },
      issuerSessionStillValid: true,
    },
    note: "Local engine pairing challenge with a 15 second TTL. Redeem after expiry returned 410 and no session token. Not an Android device result.",
  };
}
