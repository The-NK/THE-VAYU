// WQ-169 WINDOW SNAP AND LAYOUT UNDO / Nominal real workflow. Source lines 52867-52873.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-169",
  title: "WINDOW SNAP AND LAYOUT UNDO / Nominal real workflow",
  sourceLines: "52867-52873",
  criterion: "WQ-169 \u2014 Nominal real workflow\n  Setup: Initialize Two permitted applications and monitor work area. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Arrange editor and browser side-by-side, then restore prior positions.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Windows fit work area, content unchanged, undo restores coordinates when feasible.\n  Evidence: Record before/after observations and geometry comparison and rollback consistency.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOW SNAP AND LAYOUT UNDO / Nominal real workflow",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
