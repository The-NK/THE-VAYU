// WQ-162 FOCUS, CLOSE AND UNSAVED CHANGES / Plan and preview contract. Source lines 52808-52814.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-162",
  title: "FOCUS, CLOSE AND UNSAVED CHANGES / Plan and preview contract",
  sourceLines: "52808-52814",
  criterion: "WQ-162 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Two scratch editor windows, one with unsaved text) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Switch to requested window and close it only after resolving unsaved prompt. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim correct window targeted; existing app confirmation respected until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "FOCUS, CLOSE AND UNSAVED CHANGES / Plan and preview contract",
    observed: "Two saved Notepad notes and one Untitled Notepad window containing unsaved scratch text were open. Plan mode echoed the switch-and-close request. target_app was null and the hint asked for an app name. No window closed. No postconditions were listed.",
    note: "Local engine plan mode was run against the fixture this Windows session could create. The preview did not meet the plan contract. A1 owns the preview repair.",
  };
}
