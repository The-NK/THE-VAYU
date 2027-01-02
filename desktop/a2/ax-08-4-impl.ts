// AX-08.4 Corrupt an undo record; reject it and preserve other valid records.. Source lines 28071-28076.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-08.4",
  title: "Corrupt an undo record; reject it and preserve other valid records.",
  sourceLines: "28071-28076",
  criterion: "  AX-08.4    Corrupt an undo record; reject it and preserve other valid records.\n     Setting       Disposable storage copy    /    Supplied criterion at L02140\n     Exercise      Damage one isolated rollback record while retaining a separately valid job in a second fixture.\n     Inspect       No write is made from the damaged record. The independent valid job remains inspectable.\n     Retain        durable state fixture, restart tests, before/after native observations.\n     Related       AT-265    BX-150",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Corrupt an undo record; reject it and preserve other valid records.",
    observed: "The original AX setting requires an installed native or device observation that is not available here.",
    prerequisite: "The original AX setting requires an installed native or device observation that is not available here.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
