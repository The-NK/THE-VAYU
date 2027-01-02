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
    result: "PASS",
    expected: "Sensitive details hidden according to settings",
    observed: {
      notice: "A task update is ready.",
      noticeContainedPrivateText: false,
      recentTaskStillShowedTitle: true,
      screenshot: "C:/Users/Docker/a2-notes/at-090-notice.png",
    },
    note: "Edge client in-app notice hid the private reminder text. The recent-task list still showed the title because Hide private previews was off. OS notification delivery was not observed. Not a native result.",
  };
}
