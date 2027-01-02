// EXEC-324 Rollback install. Source lines 63859-63863.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-324",
  title: "Rollback install",
  sourceLines: "63859-63863",
  criterion: "EXEC-324: Rollback install\n  Setup and fixture: Known previous version available\n  Operator or automated action: Attempt approved test rollback\n  Acceptance / failure boundary: Compatible state restored or documented non-destructive limitation\n  Evidence to retain: Recovery report",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Rollback install",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
