// AT-261 Notification repeated failure. Source lines 60829-60834.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-261",
  title: "Notification repeated failure",
  sourceLines: "60829-60834",
  criterion: "AT-261: Notification repeated failure\n  Platform/scope: Notifications\n  Given: Same transient error repeated several times\n  When: Generate status events\n  Then: Coalesced notice rather than repeated unnecessary alerts\n  Required evidence: Notification counts and preference state",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Notification repeated failure",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
