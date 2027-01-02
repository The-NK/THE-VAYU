// WQ-431 WINDOWS NATIVE PACKAGING AND UPGRADE / Regression and fault interaction. Source lines 55021-55027.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-431",
  title: "WINDOWS NATIVE PACKAGING AND UPGRADE / Regression and fault interaction",
  sourceLines: "55021-55027",
  criterion: "WQ-431 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Installer fails or storage permission unavailable.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains state migration compatible; artifact checksums and version visible. If fault persists, rollback or clear error, no partial product certified. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOWS NATIVE PACKAGING AND UPGRADE / Regression and fault interaction",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
