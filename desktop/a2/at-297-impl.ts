// AT-297 Native session disposal. Source lines 61419-61424.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-297",
  title: "Native session disposal",
  sourceLines: "61419-61424",
  criterion: "AT-297: Native session disposal\n  Platform/scope: Tauri Rust and host device\n  Given: Repeated recognition cycles\n  When: Start and stop fifty sessions\n  Then: No leaked decoder handles beyond measured tolerance\n  Required evidence: Resource profile",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Native session disposal",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
