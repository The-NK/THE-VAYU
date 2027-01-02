// AT-296 Windows clean install. Source lines 61413-61418.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-296",
  title: "Windows clean install",
  sourceLines: "61413-61418",
  criterion: "AT-296: Windows clean install\n  Platform/scope: Tauri Rust and host device\n  Given: Supported Windows VM or physical PC\n  When: Install candidate and load a model\n  Then: No missing DLL or runtime dependency\n  Required evidence: Installer log and local decode",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Windows clean install",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
