// EXEC-322 Corrupt download. Source lines 63849-63853.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-322",
  title: "Corrupt download",
  sourceLines: "63849-63853",
  criterion: "EXEC-322: Corrupt download\n  Setup and fixture: Truncate installer copy\n  Operator or automated action: Validate before launch\n  Acceptance / failure boundary: Digest mismatch prevents install\n  Evidence to retain: Integrity check",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Corrupt download",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
