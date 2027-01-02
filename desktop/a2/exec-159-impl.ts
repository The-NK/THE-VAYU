// EXEC-159 Unsigned candidate. Source lines 62899-62903.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-159",
  title: "Unsigned candidate",
  sourceLines: "62899-62903",
  criterion: "EXEC-159: Unsigned candidate\n  Setup and fixture: Development unsigned installer\n  Operator or automated action: Present download\n  Acceptance / failure boundary: Clearly labelled test build\n  Evidence to retain: Release page copy",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Unsigned candidate",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
