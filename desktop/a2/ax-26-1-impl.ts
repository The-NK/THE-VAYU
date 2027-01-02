// AX-26.1 Clean installed candidate works on recorded Windows test environment.. Source lines 28521-28526.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-26.1",
  title: "Clean installed candidate works on recorded Windows test environment.",
  sourceLines: "28521-28526",
  criterion: "  AX-26.1    Clean installed candidate works on recorded Windows test environment.\n     Setting       Installed Windows    /    Supplied criterion at L02534\n     Exercise      Install the candidate on a clean disposable profile, launch, upgrade, restart and uninstall with both package types.\n     Inspect       Keep installer digests, runtime versions, startup observations and removal results separate by package.\n     Retain        installer hash, OS/runtime version, native test logs and observation records.\n     Related       CE-087    AT-097    WQ-425",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Clean installed candidate works on recorded Windows test environment.",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
