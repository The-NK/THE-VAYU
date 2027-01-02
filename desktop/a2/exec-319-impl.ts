// EXEC-319 Artifact integrity. Source lines 63834-63838.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-319",
  title: "Artifact integrity",
  sourceLines: "63834-63838",
  criterion: "EXEC-319: Artifact integrity\n  Setup and fixture: Downloaded test installer\n  Operator or automated action: Compute digest\n  Acceptance / failure boundary: Matches published candidate SHA-256\n  Evidence to retain: Hash output",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Artifact integrity",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
