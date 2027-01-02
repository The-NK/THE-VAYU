// EXEC-158 MSI or NSIS. Source lines 62894-62898.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-158",
  title: "MSI or NSIS",
  sourceLines: "62894-62898",
  criterion: "EXEC-158: MSI or NSIS\n  Setup and fixture: Produced installer artifact\n  Operator or automated action: Verify hash and metadata\n  Acceptance / failure boundary: Version and source commit documented\n  Evidence to retain: Manifest",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "MSI or NSIS",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
