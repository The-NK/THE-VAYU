// WQ-425 WINDOWS NATIVE PACKAGING AND UPGRADE / Nominal real workflow. Source lines 54979-54985.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-425",
  title: "WINDOWS NATIVE PACKAGING AND UPGRADE / Nominal real workflow",
  sourceLines: "54979-54985",
  criterion: "WQ-425 \u2014 Nominal real workflow\n  Setup: Initialize Approved Windows test profile, verified prior and candidate installer artifacts. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Install previous version then authorized update, launch and uninstall.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: State migration compatible; artifact checksums and version visible.\n  Evidence: Record before/after observations and native build and actual installer results.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOWS NATIVE PACKAGING AND UPGRADE / Nominal real workflow",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
