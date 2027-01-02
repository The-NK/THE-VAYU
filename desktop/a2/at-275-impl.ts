// AT-275 NVDA task approval. Source lines 60913-60918.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-275",
  title: "NVDA task approval",
  sourceLines: "60913-60918",
  criterion: "AT-275: NVDA task approval\n  Platform/scope: Windows\n  Given: Native app and actual NVDA available\n  When: Navigate generated plan and reject consequential action\n  Then: Readable exact proposal and confirmation controls; no execution\n  Required evidence: Manual accessibility notes and zero write trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "NVDA task approval",
    observed: "The required screen reader or manual accessibility session is not available on this host.",
    prerequisite: "The required screen reader or manual accessibility session is not available on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
