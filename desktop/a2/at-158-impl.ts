// AT-158 Manual NVDA audit. Source lines 59669-59674.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-158",
  title: "Manual NVDA audit",
  sourceLines: "59669-59674",
  criterion: "AT-158: Manual NVDA audit\n  Platform/scope: Windows\n  Given: Actual app running with NVDA\n  When: Use keyboard to complete setup, select mode and review confirmation\n  Then: Core workflow usable with meaningful announcements and focus order\n  Required evidence: Manual audit checklist and issues",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Manual NVDA audit",
    observed: "The required screen reader or manual accessibility session is not available on this host.",
    prerequisite: "The required screen reader or manual accessibility session is not available on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
