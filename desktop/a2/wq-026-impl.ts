// WQ-026 MULTI-MONITOR DRAG AND DPI SCALING / Plan and preview contract. Source lines 51686-51692.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-026",
  title: "MULTI-MONITOR DRAG AND DPI SCALING / Plan and preview contract",
  sourceLines: "51686-51692",
  criterion: "WQ-026 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Windows two monitors with different scale factors; test layouts and disconnected spare) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Drag compact orb across monitor edges, expand, move monitor and restore. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim orb stays reachable within display work areas with correctly transformed hit targets until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "MULTI-MONITOR DRAG AND DPI SCALING / Plan and preview contract",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
