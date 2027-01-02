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
    result: "FAIL",
    expected: "WINDOW WORKSPACE PRESET / Plan and preview contract",
    observed: "Edge showed the Python docs tab, Notepad was open, and Edge displayed a2-study.pdf. Plan mode echoed the study-layout request, targeted Vayu, and returned allow. The windows were not rearranged. No postconditions were listed.",
    note: "Local engine plan mode was run against the fixture this Windows session could create. The preview did not meet the plan contract. A1 owns the preview repair.",
  };
}
