// AT-368 Telugu long text. Source lines 61845-61850.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-368",
  title: "Telugu long text",
  sourceLines: "61845-61850",
  criterion: "AT-368: Telugu long text\n  Platform/scope: Desktop Android and web\n  Given: Multilingual settings and composer strings\n  When: Render at enlarged text scale\n  Then: No clipped required controls\n  Required evidence: Screenshots",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Telugu long text",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
