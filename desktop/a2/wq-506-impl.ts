// WQ-506 PERFORMANCE AND RESOURCE PRESSURE / Plan and preview contract. Source lines 55646-55652.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-506",
  title: "PERFORMANCE AND RESOURCE PRESSURE / Plan and preview contract",
  sourceLines: "55646-55652",
  criterion: "WQ-506 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Actual native test device; idle, listening, active and concurrent tasks) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Measure cold startup, hotkey-to-first-paint, response and action completion. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim report p50/p95 and hardware, correctness maintained under load until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "PERFORMANCE AND RESOURCE PRESSURE / Plan and preview contract",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
