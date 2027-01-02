// AX-26.2 The native control path performs and observes real disposable app actions.. Source lines 28527-28532.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-26.2",
  title: "The native control path performs and observes real disposable app actions.",
  sourceLines: "28527-28532",
  criterion: "  AX-26.2    The native control path performs and observes real disposable app actions.\n     Setting       Installed Windows    /    Supplied criterion at L02535\n     Exercise      Choose a test app, execute one permitted move and compare a separate native query with the requested position.\n     Inspect       Match process lifetime, window identity, work area and bounds. An app log alone cannot confirm movement.\n     Retain        installer hash, OS/runtime version, native test logs and observation records.\n     Related       BX-018    BX-048",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "The native control path performs and observes real disposable app actions.",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
