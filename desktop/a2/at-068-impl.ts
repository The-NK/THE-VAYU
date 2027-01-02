// AT-068 Device offline. Source lines 58830-58835.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-068",
  title: "Device offline",
  sourceLines: "58830-58835",
  criterion: "AT-068: Device offline\n  Platform/scope: Backend/UI\n  Given: Native companion disconnected\n  When: Request local app action\n  Then: Clear unavailable state, no fabricated launch\n  Required evidence: Connection state and zero action outcome",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Device offline",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
