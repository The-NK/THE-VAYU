// AT-319 Focus keyboard. Source lines 61551-61556.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-319",
  title: "Focus keyboard",
  sourceLines: "61551-61556",
  criterion: "AT-319: Focus keyboard\n  Platform/scope: Windows native floating assistant\n  Given: Another app is active\n  When: Invoke allowed orb shortcut and escape\n  Then: No unwanted focus theft or capture\n  Required evidence: Manual checklist",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Focus keyboard",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
