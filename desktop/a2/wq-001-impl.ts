// WQ-001 NATIVE LAUNCH AND VERSION HANDSHAKE / Nominal real workflow. Source lines 51481-51487.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-001",
  title: "NATIVE LAUNCH AND VERSION HANDSHAKE / Nominal real workflow",
  sourceLines: "51481-51487",
  criterion: "WQ-001 \u2014 Nominal real workflow\n  Setup: Initialize Windows approved test machine; disposable profile, built installer and engine version endpoint. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Launch Vayu from Start menu, pair to isolated test backend and open settings.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Actual native process starts; compatible engine status appears; correct account selected.\n  Evidence: Record before/after observations and cold startup, handshake latency and fail-closed result.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "NATIVE LAUNCH AND VERSION HANDSHAKE / Nominal real workflow",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
