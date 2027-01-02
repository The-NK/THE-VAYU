// AX-08.1 Restart the app after a reversible layout change, then recover Undo.. Source lines 28053-28058.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-08.1",
  title: "Restart the app after a reversible layout change, then recover Undo.",
  sourceLines: "28053-28058",
  criterion: "  AX-08.1    Restart the app after a reversible layout change, then recover Undo.\n     Setting       Restartable Windows build    /    Supplied criterion at L02137\n     Exercise      Apply two reversible changes, terminate the complete app and restart under the same test account.\n     Inspect       After fresh review, restore the matching objects and inspect their actual pre-task positions.\n     Retain        durable state fixture, restart tests, before/after native observations.\n     Related       BX-066    WQ-473",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Restart the app after a reversible layout change, then recover Undo.",
    observed: "The original AX setting requires an installed native or device observation that is not available here.",
    prerequisite: "The original AX setting requires an installed native or device observation that is not available here.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
