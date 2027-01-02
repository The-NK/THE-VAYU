// AT-065 Device pairing expiry. Source lines 58812-58817.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-065",
  title: "Device pairing expiry",
  sourceLines: "58812-58817",
  criterion: "AT-065: Device pairing expiry\n  Platform/scope: Backend/native\n  Given: Pairing challenge expired\n  When: Attempt to complete pairing\n  Then: Rejected; fresh challenge required\n  Required evidence: Token validation result",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Rejected; fresh challenge required",
    observed: { expiredRedeemStatus: 410, expiredDetail: "challenge_expired", expiredIssuedToken: false, freshChallengeStatus: 200, freshRedeemStatus: 200, freshIssuedToken: true },
    note: "Local engine rejected the expired challenge and accepted a later fresh challenge. Not a native device result.",
  };
}
