// AT-090 Notification privacy. Source lines 58962-58967.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-090",
  title: "Notification privacy",
  sourceLines: "58962-58967",
  criterion: "AT-090: Notification privacy\n  Platform/scope: Native clients\n  Given: Private test reminder text\n  When: Display notification with privacy mode enabled\n  Then: Sensitive details hidden according to settings\n  Required evidence: Notification screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Notification privacy",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
