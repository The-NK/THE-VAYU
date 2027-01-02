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
    prerequisite: "Native app and NVDA are required to navigate a generated plan and reject it. The installed Windows client is absent. Edge NVDA announcements were recorded separately and are not this native result.",
    note: "NVDA 2026.3.3 speech logging works on this host. The earlier statement that NVDA was not installed was wrong.",
  };
}
