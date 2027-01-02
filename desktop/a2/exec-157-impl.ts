// EXEC-157 Clean checkout. Source lines 62889-62893.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-157",
  title: "Clean checkout",
  sourceLines: "62889-62893",
  criterion: "EXEC-157: Clean checkout\n  Setup and fixture: Windows CI VM\n  Operator or automated action: Build native candidate\n  Acceptance / failure boundary: Compiler and packaging outputs succeed or precise error\n  Evidence to retain: CI job",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Clean checkout",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
