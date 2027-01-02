// AT-281 Pinned source build. Source lines 61323-61328.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-281",
  title: "Pinned source build",
  sourceLines: "61323-61328",
  criterion: "AT-281: Pinned source build\n  Platform/scope: Local native/WASM build\n  Given: Fresh checkout on supported runner\n  When: Build the pinned release and compare manifest\n  Then: Expected revision, target and digest recorded\n  Required evidence: Build log and manifest",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Pinned source build",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
