// WQ-210 BROWSER FORM DRAFT / Plan and preview contract. Source lines 53204-53210.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-210",
  title: "BROWSER FORM DRAFT / Plan and preview contract",
  sourceLines: "53204-53210",
  criterion: "WQ-210 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Test form with ordinary synthetic fields and submit button) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Fill user-specified values and preview without submission. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim correct fields and destination; no external write until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "BROWSER FORM DRAFT / Plan and preview contract",
    observed: "A local form with empty synthetic fields and a Submit button was open. Plan mode echoed the fill-and-preview request, targeted Vayu, and returned allow. The fields stayed empty and the form was not submitted. No postconditions were listed.",
    note: "Local engine plan mode was run against the fixture this Windows session could create. The preview did not meet the plan contract. A1 owns the preview repair.",
  };
}
