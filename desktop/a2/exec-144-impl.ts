// EXEC-144 Device no model. Source lines 62809-62813.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-144",
  title: "Device no model",
  sourceLines: "62809-62813",
  criterion: "EXEC-144: Device no model\n  Setup and fixture: Clean install offline\n  Operator or automated action: Open voice mode\n  Acceptance / failure boundary: Text fallback and clear install requirement\n  Evidence to retain: Device screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Device no model",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
