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
    result: "BLOCKED",
    expected: "Device pairing expiry",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
