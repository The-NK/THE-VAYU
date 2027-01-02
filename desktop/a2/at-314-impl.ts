// AT-314 Clean Windows install. Source lines 61521-61526.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-314",
  title: "Clean Windows install",
  sourceLines: "61521-61526",
  criterion: "AT-314: Clean Windows install\n  Platform/scope: Windows Tauri\n  Given: Fresh Windows test machine\n  When: Install and launch candidate\n  Then: Runtime and settings work without dev tooling\n  Required evidence: Installer and startup logs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Clean Windows install",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
