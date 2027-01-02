// WQ-178 WINDOW WORKSPACE PRESET / Plan and preview contract. Source lines 52940-52946.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-178",
  title: "WINDOW WORKSPACE PRESET / Plan and preview contract",
  sourceLines: "52940-52946",
  criterion: "WQ-178 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Owner-selected study layout with browser, notes and PDF viewer) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Preview preset; open or arrange only approved listed apps. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim all permitted apps arranged, no surprise launch or closure until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOW WORKSPACE PRESET / Plan and preview contract",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
