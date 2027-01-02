// AT-267 Cold start benchmark. Source lines 60865-60870.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-267",
  title: "Cold start benchmark",
  sourceLines: "60865-60870",
  criterion: "AT-267: Cold start benchmark\n  Platform/scope: Staging\n  Given: Authorized test deployment or suitable isolated reproduction\n  When: Measure first useful API/assistant response after idle\n  Then: Report real conditions, p50/p95 or meaningful individual samples; no always-on claims\n  Required evidence: Timestamped benchmark and service configuration",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Cold start benchmark",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
