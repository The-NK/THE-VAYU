// AX-07.4 Undo restores only the windows actually changed by the job.. Source lines 28045-28050.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-07.4",
  title: "Undo restores only the windows actually changed by the job.",
  sourceLines: "28045-28050",
  criterion: "  AX-07.4    Undo restores only the windows actually changed by the job.\n     Setting       Installed Windows    /    Supplied criterion at L02118\n     Exercise      Restore a partial layout after resizing one previously moved window by hand.\n     Inspect       Compare the eligible target list with actual writes. Preserve the later resize and the unrelated editor.\n     Retain        before/after bounds, selected IDs, approved plan and native observations.\n     Related       BX-066    WQ-321",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Undo restores only the windows actually changed by the job.",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
