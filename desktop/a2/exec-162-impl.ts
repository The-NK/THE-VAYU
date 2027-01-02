// EXEC-162 Uninstall. Source lines 62914-62918.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-162",
  title: "Uninstall",
  sourceLines: "62914-62918",
  criterion: "EXEC-162: Uninstall\n  Setup and fixture: Test installation\n  Operator or automated action: Remove with retain-data selection\n  Acceptance / failure boundary: Processes stop; chosen state preserved\n  Evidence to retain: Uninstall log",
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
