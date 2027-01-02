// AT-316 Uninstall. Source lines 61533-61538.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-316",
  title: "Uninstall",
  sourceLines: "61533-61538",
  criterion: "AT-316: Uninstall\n  Platform/scope: Windows Tauri\n  Given: Installed test app\n  When: Uninstall with retain-data option\n  Then: No orphan running process; retained state documented\n  Required evidence: Uninstaller log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Uninstall",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
