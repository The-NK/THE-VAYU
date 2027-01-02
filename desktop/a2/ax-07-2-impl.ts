// AX-07.2 Correcting a selected window changes the exact target.. Source lines 28033-28038.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-07.2",
  title: "Correcting a selected window changes the exact target.",
  sourceLines: "28033-28038",
  criterion: "  AX-07.2    Correcting a selected window changes the exact target.\n     Setting       Installed Windows    /    Supplied criterion at L02116\n     Exercise      Switch Notes from instance A to B during review and re-open the preview.\n     Inspect       Only the corrected identity receives the reviewed move. A retains its original rectangle.\n     Retain        before/after bounds, selected IDs, approved plan and native observations.\n     Related       BX-045    WQ-169",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Correcting a selected window changes the exact target.",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
