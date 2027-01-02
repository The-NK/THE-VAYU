// AT-286 Remove pack during use. Source lines 61353-61358.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-286",
  title: "Remove pack during use",
  sourceLines: "61353-61358",
  criterion: "AT-286: Remove pack during use\n  Platform/scope: All offline speech clients\n  Given: Active transcription session\n  When: Request removal\n  Then: Removal deferred or declined until release\n  Required evidence: State transition and retained transcript",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Remove pack during use",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
