// WQ-002 NATIVE LAUNCH AND VERSION HANDSHAKE / Plan and preview contract. Source lines 51488-51494.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-002",
  title: "NATIVE LAUNCH AND VERSION HANDSHAKE / Plan and preview contract",
  sourceLines: "51488-51494",
  criterion: "WQ-002 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Windows approved test machine; disposable profile, built installer and engine version endpoint) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Launch Vayu from Start menu, pair to isolated test backend and open settings. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim actual native process starts; compatible engine status appears; correct account selected until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "NATIVE LAUNCH AND VERSION HANDSHAKE / Plan and preview contract",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
