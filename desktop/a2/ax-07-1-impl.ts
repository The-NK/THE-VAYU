// AX-07.1 A multilingual study request yields the same intended layout.. Source lines 28027-28032.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-07.1",
  title: "A multilingual study request yields the same intended layout.",
  sourceLines: "28027-28032",
  criterion: "  AX-07.1    A multilingual study request yields the same intended layout.\n     Setting       Multilingual Windows    /    Supplied criterion at L02115\n     Exercise      Use all five S01 forms with the same two windows and one untouched editor. Keep the current display scale fixed.\n     Inspect       Compare typed plan fields across the five runs and verify physical rectangles separately from text.\n     Retain        before/after bounds, selected IDs, approved plan and native observations.\n     Related       BX-064    WQ-177",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "A multilingual study request yields the same intended layout.",
    observed: "The original AX setting requires an installed native or device observation that is not available here.",
    prerequisite: "The original AX setting requires an installed native or device observation that is not available here.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
