// WQ-018 DESKTOP TOPMOST AND FOCUS / Plan and preview contract. Source lines 51620-51626.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-018",
  title: "DESKTOP TOPMOST AND FOCUS / Plan and preview contract",
  sourceLines: "51620-51626",
  criterion: "WQ-018 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Two benign applications; one text editor with unsaved scratch content) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Pin Vayu then unpin and focus chosen editor. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim topmost toggles correctly; editor focus follows deliberate selection until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DESKTOP TOPMOST AND FOCUS / Plan and preview contract",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
