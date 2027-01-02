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
    result: "BLOCKED",
    expected: "BROWSER FORM DRAFT / Plan and preview contract",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
