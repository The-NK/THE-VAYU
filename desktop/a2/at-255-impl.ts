// AT-255 Device target ambiguity. Source lines 60793-60798.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-255",
  title: "Device target ambiguity",
  sourceLines: "60793-60798",
  criterion: "AT-255: Device target ambiguity\n  Platform/scope: Agent\n  Given: Two paired test devices can execute a local operation\n  When: Request action without identifying target\n  Then: Uses clear configured default or asks; does not send to both silently\n  Required evidence: Dispatch audit and selected target",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Device target ambiguity",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
