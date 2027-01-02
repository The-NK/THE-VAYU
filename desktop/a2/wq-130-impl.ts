// WQ-130 CLICK AND DOUBLE-CLICK BEHAVIOR / Plan and preview contract. Source lines 52544-52550.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-130",
  title: "CLICK AND DOUBLE-CLICK BEHAVIOR / Plan and preview contract",
  sourceLines: "52544-52550",
  criterion: "WQ-130 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Benign test list with selectable row and open detail button) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Select specified row, open details using documented action semantics. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim correct item and detail page observed; no accidental adjacent activation until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "CLICK AND DOUBLE-CLICK BEHAVIOR / Plan and preview contract",
    observed: "A local list with Row A, Row B, and Open detail was open. Plan mode echoed the select-and-open request, targeted Vayu, and returned allow. The rows were unchanged. No postconditions were listed.",
    note: "Local engine plan mode was run against the fixture this Windows session could create. The preview did not meet the plan contract. A1 owns the preview repair.",
  };
}
