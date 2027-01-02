// AT-049 Lock-screen behavior. Source lines 58716-58721.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-049",
  title: "Lock-screen behavior",
  sourceLines: "58716-58721",
  criterion: "AT-049: Lock-screen behavior\n  Platform/scope: Native clients\n  Given: Device locked or screen restricted\n  When: Receive task notification\n  Then: No sensitive content shown without configured permission\n  Required evidence: Notification screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Lock-screen behavior",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
