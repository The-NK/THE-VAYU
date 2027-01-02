// WQ-427 WINDOWS NATIVE PACKAGING AND UPGRADE / Fault injection and graceful outcome. Source lines 54993-54999.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-427",
  title: "WINDOWS NATIVE PACKAGING AND UPGRADE / Fault injection and graceful outcome",
  sourceLines: "54993-54999",
  criterion: "WQ-427 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Approved Windows test profile, verified prior and candidate installer artifacts with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Installer fails or storage permission unavailable.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Rollback or clear error, no partial product certified.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOWS NATIVE PACKAGING AND UPGRADE / Fault injection and graceful outcome",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
