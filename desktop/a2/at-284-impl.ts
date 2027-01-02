// AT-284 Interrupted pack download. Source lines 61341-61346.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-284",
  title: "Interrupted pack download",
  sourceLines: "61341-61346",
  criterion: "AT-284: Interrupted pack download\n  Platform/scope: All offline speech clients\n  Given: Partial approved pack\n  When: Disconnect network then reconnect and resume\n  Then: No corrupt activation; verified bytes reused\n  Required evidence: Download state and checksum",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Interrupted pack download",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
