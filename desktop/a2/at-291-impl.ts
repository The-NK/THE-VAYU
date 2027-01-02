// AT-291 Stop race. Source lines 61383-61388.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-291",
  title: "Stop race",
  sourceLines: "61383-61388",
  criterion: "AT-291: Stop race\n  Platform/scope: Voice composer and orb\n  Given: Queued decode callback\n  When: Stop then immediately start another session\n  Then: Stale events cannot alter new session\n  Required evidence: Race regression trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Stop race",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
