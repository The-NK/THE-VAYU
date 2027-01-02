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
    result: "BLOCKED",
    expected: "Device wrong account",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
