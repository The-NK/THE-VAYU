// AT-315 Upgrade. Source lines 61527-61532.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-315",
  title: "Upgrade",
  sourceLines: "61527-61532",
  criterion: "AT-315: Upgrade\n  Platform/scope: Windows Tauri\n  Given: Previous Vayu version with sample data\n  When: Install new build\n  Then: Conversations and settings migrate correctly\n  Required evidence: Before and after hashes",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Upgrade",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
