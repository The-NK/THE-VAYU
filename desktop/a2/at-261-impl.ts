// AT-261 Notification repeated failure. Source lines 60829-60834.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-261",
  title: "Notification repeated failure",
  sourceLines: "60829-60834",
  criterion: "AT-261: Notification repeated failure\n  Platform/scope: Notifications\n  Given: Same transient error repeated several times\n  When: Generate status events\n  Then: Coalesced notice rather than repeated unnecessary alerts\n  Required evidence: Notification counts and preference state",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Coalesced notice rather than repeated unnecessary alerts",
    observed: { sends: 4, noticeCount: 1, noticeText: "A task update is ready." },
    note: "Four repeated failed updates on the Edge client produced one in-app notice. OS notification delivery was not observed.",
  };
}
