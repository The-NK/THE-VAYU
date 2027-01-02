// AT-292 Silence timeout. Source lines 61389-61394.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-292",
  title: "Silence timeout",
  sourceLines: "61389-61394",
  criterion: "AT-292: Silence timeout\n  Platform/scope: Voice composer and orb\n  Given: No spoken words after activation\n  When: Wait for configured timeout\n  Then: Capture stops with no fabricated transcript\n  Required evidence: Timer and state log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Silence timeout",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
