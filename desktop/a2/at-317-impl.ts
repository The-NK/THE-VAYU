// AT-317 Monitor disconnect. Source lines 61539-61544.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-317",
  title: "Monitor disconnect",
  sourceLines: "61539-61544",
  criterion: "AT-317: Monitor disconnect\n  Platform/scope: Windows native floating assistant\n  Given: Orb placed on external display\n  When: Detach external monitor\n  Then: Orb relocates into primary work area\n  Required evidence: Screen recording",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Monitor disconnect",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
