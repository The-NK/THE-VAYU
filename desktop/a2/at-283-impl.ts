// AT-283 License audit. Source lines 61335-61340.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-283",
  title: "License audit",
  sourceLines: "61335-61340",
  criterion: "AT-283: License audit\n  Platform/scope: Local native/WASM build\n  Given: Candidate installer and model pack\n  When: Inspect notices and pinned licenses\n  Then: Required attribution and distribution conditions accounted for\n  Required evidence: Dependency notice list",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "License audit",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
