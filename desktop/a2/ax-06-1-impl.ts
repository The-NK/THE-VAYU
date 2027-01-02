// AX-06.1 Two Notepad instances are distinguished and the selected one moves.. Source lines 28001-28006.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-06.1",
  title: "Two Notepad instances are distinguished and the selected one moves.",
  sourceLines: "28001-28006",
  criterion: "  AX-06.1    Two Notepad instances are distinguished and the selected one moves.\n     Setting       Installed Windows    /    Supplied criterion at L02093\n     Exercise      Give two editor instances the same visible title and choose the second by its preview identity.\n     Inspect       Confirm the second handle and process moved and the first rectangle, selection and caret stayed unchanged.\n     Retain        independent window observations, native logs and disposable app fixtures.\n     Related       BX-045    BX-050",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Two Notepad instances are distinguished and the selected one moves.",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
