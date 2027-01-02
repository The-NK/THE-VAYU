// WQ-154 KEYBOARD SHORTCUTS AND NAVIGATION / Plan and preview contract. Source lines 52742-52748.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-154",
  title: "KEYBOARD SHORTCUTS AND NAVIGATION / Plan and preview contract",
  sourceLines: "52742-52748",
  criterion: "WQ-154 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Ordinary app with documented safe shortcut tests) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Navigate to next tab or invoke user-requested copy in selected app. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim expected current tab/selection without accidental global shortcut until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "KEYBOARD SHORTCUTS AND NAVIGATION / Plan and preview contract",
    observed: "Notepad had the scratch note selected from offset 0 to 38. Plan mode echoed the copy request, targeted Vayu, and returned allow. The selection was not copied by the plan. No postconditions were listed.",
    note: "Local engine plan mode was run against the fixture this Windows session could create. The preview did not meet the plan contract. A1 owns the preview repair.",
  };
}
