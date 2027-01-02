// EXEC-321 Unsigned package. Source lines 63844-63848.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-321",
  title: "Unsigned package",
  sourceLines: "63844-63848",
  criterion: "EXEC-321: Unsigned package\n  Setup and fixture: Test build lacks release signature\n  Operator or automated action: Present to owner\n  Acceptance / failure boundary: Explicit unsigned status and safe installation instructions\n  Evidence to retain: Release note",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Unsigned package",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
