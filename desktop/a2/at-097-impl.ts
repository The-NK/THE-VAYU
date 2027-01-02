// AT-097 Desktop installer verification. Source lines 59004-59009.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-097",
  title: "Desktop installer verification",
  sourceLines: "59004-59009",
  criterion: "AT-097: Desktop installer verification\n  Platform/scope: Windows\n  Given: Authorized unsigned development artifact or approved signing setup\n  When: Build and run test package\n  Then: Launch succeeds or precise blocker recorded; no public distribution\n  Required evidence: Artifact checksum and platform test log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Desktop installer verification",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
