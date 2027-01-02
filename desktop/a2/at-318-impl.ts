// AT-318 DPI transitions. Source lines 61545-61550.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-318",
  title: "DPI transitions",
  sourceLines: "61545-61550",
  criterion: "AT-318: DPI transitions\n  Platform/scope: Windows native floating assistant\n  Given: 100 and 150 percent displays\n  When: Drag orb across screens\n  Then: No clipped controls or invalid position\n  Required evidence: Screenshots and coordinates",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DPI transitions",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
