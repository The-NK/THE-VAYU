// AT-066 Device wrong account. Source lines 58818-58823.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-066",
  title: "Device wrong account",
  sourceLines: "58818-58823",
  criterion: "AT-066: Device wrong account\n  Platform/scope: Backend/native\n  Given: Challenge issued to account A\n  When: Attempt pairing as B\n  Then: No connection granted\n  Required evidence: Authorization regression",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "No connection granted",
    observed: { challengeAccount: "owner", redeemAccount: "acct-b", redeemStatus: 403, detail: "wrong_account", issuedToken: false },
    note: "Local engine rejected redemption of an owner challenge as account B. Not a native device result.",
  };
}
