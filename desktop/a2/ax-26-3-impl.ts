// AX-26.3 Previous lost-reply and Study Space scenarios remain correct.. Source lines 28533-28538.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-26.3",
  title: "Previous lost-reply and Study Space scenarios remain correct.",
  sourceLines: "28533-28538",
  criterion: "  AX-26.3    Previous lost-reply and Study Space scenarios remain correct.\n     Setting       Installed Windows    /    Supplied criterion at L02536\n     Exercise      Repeat S01 with a lost final receipt and a partial interruption while another editor has an unsaved selection.\n     Inspect       Observe each window independently, preserve the caret and show no duplicate movement after reconnect.\n     Retain        installer hash, OS/runtime version, native test logs and observation records.\n     Related       BX-064    BX-082",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Previous lost-reply and Study Space scenarios remain correct.",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
