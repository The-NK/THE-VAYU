// AT-069 Unsupported application. Source lines 58836-58841.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-069",
  title: "Unsupported application",
  sourceLines: "58836-58841",
  criterion: "AT-069: Unsupported application\n  Platform/scope: Native clients\n  Given: Requested app not installed or outside allowed list\n  When: Ask to open it\n  Then: Honest missing/unsupported response without installation\n  Required evidence: Adapter test and permission trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Unsupported application",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
