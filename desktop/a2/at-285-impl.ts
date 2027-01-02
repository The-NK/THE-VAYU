// AT-285 Low disk space. Source lines 61347-61352.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-285",
  title: "Low disk space",
  sourceLines: "61347-61352",
  criterion: "AT-285: Low disk space\n  Platform/scope: All offline speech clients\n  Given: Device below required temporary space\n  When: Request model download\n  Then: Clear storage warning and no partial activation\n  Required evidence: Free-space check and UI capture",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Low disk space",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
